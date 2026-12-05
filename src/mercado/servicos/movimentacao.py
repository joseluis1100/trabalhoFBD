from datetime import date

from psycopg import Connection
from psycopg_pool import ConnectionPool

from mercado.dto import (
    AuditoriaMovimentacao,
    EntradaNova,
    MovimentacaoRegistrada,
    SaidaNova,
    VendaNova,
    VendaRegistrada,
)
from mercado.erros import DadosInvalidos, NaoEncontrado, RegraViolada
from mercado.repositorios import LoteRepositorio, MovimentacaoRepositorio, ProdutoRepositorio
from mercado.servicos.base import id_fornecedor, id_funcionario, transacao, validar_paginacao


def _baixar_lote(
    conn: Connection,
    funcionario_id: int,
    produto_id: int,
    num_lote: int,
    qtd: int,
    motivo_baixa: str,
) -> MovimentacaoRegistrada:
    """Atualiza lote com trava FOR UPDATE, valida regras e registra saída."""
    lotes = LoteRepositorio(conn)
    lote = lotes.bloquear(produto_id, num_lote)
    if lote is None:
        raise NaoEncontrado("lote", f"produto {produto_id}, lote {num_lote}")
    if "venda" in motivo_baixa.lower() and lote.data_validade < date.today():
        raise RegraViolada(
            f"Lote {num_lote} do produto {produto_id} venceu em {lote.data_validade}; "
            "venda não permitida"
        )
    if lote.qtd < qtd:
        raise RegraViolada(
            f"Estoque insuficiente no lote {num_lote} do produto {produto_id} "
            f"(disponível: {lote.qtd}, solicitado: {qtd})"
        )
    lote_atualizado = lotes.ajustar_qtd(produto_id, num_lote, -qtd)
    movs = MovimentacaoRepositorio(conn)
    mov_id, data_hora = movs.inserir_movimentacao(funcionario_id, produto_id, num_lote, qtd)
    movs.inserir_saida(mov_id, motivo_baixa)
    return MovimentacaoRegistrada(
        id=mov_id,
        tipo_operacao="SAÍDA",
        funcionario_id=funcionario_id,
        produto_id=produto_id,
        num_lote=num_lote,
        data_hora=data_hora,
        qtd_movimentada=qtd,
        estoque_lote_atual=lote_atualizado.qtd,
    )


class MovimentacaoServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def registrar_entrada(self, nova: EntradaNova) -> MovimentacaoRegistrada:
        """Cria ou reabastece lote, registra movimentação e nota fiscal numa transação."""
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, nova.funcionario)
            forn_id = id_fornecedor(conn, nova.fornecedor)
            if ProdutoRepositorio(conn).obter(nova.produto_id) is None:
                raise NaoEncontrado("produto", nova.produto_id)
            lotes = LoteRepositorio(conn)
            lote = lotes.bloquear(nova.produto_id, nova.num_lote)
            if lote is None:
                if nova.data_validade is None:
                    raise DadosInvalidos(
                        "Informe a data de validade para cadastrar um lote novo"
                    )
                if nova.data_validade < date.today():
                    raise RegraViolada("Não é permitido dar entrada em lote já vencido")
                lote = lotes.inserir(nova.produto_id, nova.num_lote, nova.data_validade, nova.qtd)
            else:
                if nova.data_validade is not None and nova.data_validade != lote.data_validade:
                    raise RegraViolada(
                        f"Data de validade ({nova.data_validade}) diverge da cadastrada no "
                        f"lote ({lote.data_validade})"
                    )
                lote = lotes.ajustar_qtd(nova.produto_id, nova.num_lote, nova.qtd)
            movs = MovimentacaoRepositorio(conn)
            mov_id, data_hora = movs.inserir_movimentacao(
                fid, nova.produto_id, nova.num_lote, nova.qtd
            )
            movs.inserir_entrada(mov_id, forn_id, nova.nota_fiscal)
            return MovimentacaoRegistrada(
                id=mov_id,
                tipo_operacao="ENTRADA",
                funcionario_id=fid,
                produto_id=nova.produto_id,
                num_lote=nova.num_lote,
                data_hora=data_hora,
                qtd_movimentada=nova.qtd,
                estoque_lote_atual=lote.qtd,
            )

    def registrar_saida(self, nova: SaidaNova) -> MovimentacaoRegistrada:
        """Registra baixa de estoque em lote existente numa única transação."""
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, nova.funcionario)
            return _baixar_lote(
                conn, fid, nova.produto_id, nova.num_lote, nova.qtd, nova.motivo_baixa
            )

    def registrar_venda(self, venda: VendaNova) -> VendaRegistrada:
        """Registra múltiplos itens vendidos numa única transação (tudo ou nada)."""
        with transacao(self.pool) as conn:
            fid = id_funcionario(conn, venda.funcionario)
            registradas = [
                _baixar_lote(
                    conn, fid, item.produto_id, item.num_lote, item.qtd, venda.motivo_baixa
                )
                for item in venda.itens
            ]
            return VendaRegistrada(
                movimentacoes=registradas,
                total_itens=len(registradas),
                total_unidades=sum(m.qtd_movimentada for m in registradas),
            )

    def obter(self, id: int) -> AuditoriaMovimentacao:
        with transacao(self.pool) as conn:
            mov = MovimentacaoRepositorio(conn).obter(id)
        if mov is None:
            raise NaoEncontrado("movimentação", id)
        return mov

    def listar(
        self,
        *,
        tipo_operacao: str | None = None,
        produto_id: int | None = None,
        funcionario_id: int | None = None,
        limite: int = 20,
        pagina: int = 1,
    ) -> list[AuditoriaMovimentacao]:
        offset = validar_paginacao(limite, pagina)
        tipo = _normalizar_tipo(tipo_operacao)
        with transacao(self.pool) as conn:
            return MovimentacaoRepositorio(conn).buscar(
                tipo_operacao=tipo,
                produto_id=produto_id,
                funcionario_id=funcionario_id,
                limite=limite,
                offset=offset,
            )


def _normalizar_tipo(tipo: str | None) -> str | None:
    if tipo is None:
        return None
    t = tipo.strip().upper()
    if t == "SAIDA":
        t = "SAÍDA"
    if t not in ("ENTRADA", "SAÍDA"):
        raise DadosInvalidos("Tipo de operação inválido; use ENTRADA ou SAÍDA")
    return t
