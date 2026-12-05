from psycopg_pool import ConnectionPool

from mercado.dto import (
    AuditoriaMovimentacao,
    DesempenhoFornecedor,
    EscalaFuncionario,
    EstoqueBaixo,
    FornecedorCategoria,
    LoteValidade,
    PainelEstoque,
    PerdaOperacional,
    ProdutoAcimaMedia,
    RastreabilidadeProduto,
)
from mercado.erros import DadosInvalidos, NaoEncontrado
from mercado.repositorios import ProdutoRepositorio, RelatorioRepositorio
from mercado.servicos.base import transacao
from mercado.servicos.movimentacao import _normalizar_tipo


class RelatorioServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def painel_estoque(self, categoria_id: int | None = None) -> list[PainelEstoque]:
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).painel_estoque(categoria_id)

    def auditoria(
        self, *, tipo_operacao: str | None = None, produto_id: int | None = None
    ) -> list[AuditoriaMovimentacao]:
        tipo = _normalizar_tipo(tipo_operacao)
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).auditoria(tipo, produto_id)

    def validade(
        self, dias: int = 45, incluir_vencidos: bool = False
    ) -> list[LoteValidade]:
        if dias < 0:
            raise DadosInvalidos("O número de dias não pode ser negativo")
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).validade(dias, incluir_vencidos)

    def rastreabilidade(self, produto_id: int) -> list[RastreabilidadeProduto]:
        with transacao(self.pool) as conn:
            if ProdutoRepositorio(conn).obter(produto_id) is None:
                raise NaoEncontrado("produto", produto_id)
            return RelatorioRepositorio(conn).rastreabilidade(produto_id)

    def estoque_baixo(self, categoria_id: int | None = None) -> list[EstoqueBaixo]:
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).estoque_baixo(categoria_id)

    def fornecedores_por_categoria(self, categoria: str) -> list[FornecedorCategoria]:
        nome = categoria.strip()
        if not nome:
            raise DadosInvalidos("Informe o nome da categoria")
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).fornecedores_por_categoria(nome)

    def desempenho_fornecedores(self, min_entregas: int = 0) -> list[DesempenhoFornecedor]:
        if min_entregas < 0:
            raise DadosInvalidos("O mínimo de entregas não pode ser negativo")
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).desempenho_fornecedores(min_entregas)

    def acima_media(self, min_estoque: int = 1) -> list[ProdutoAcimaMedia]:
        if min_estoque < 1:
            raise DadosInvalidos("O estoque mínimo do filtro deve ser pelo menos 1")
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).acima_media(min_estoque)

    def perdas(self) -> list[PerdaOperacional]:
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).perdas()

    def escalas(self, termo_escala: str = "Sábado") -> list[EscalaFuncionario]:
        termo = termo_escala.strip()
        if not termo:
            raise DadosInvalidos("Informe um termo para filtrar a escala")
        with transacao(self.pool) as conn:
            return RelatorioRepositorio(conn).escalas(termo)
