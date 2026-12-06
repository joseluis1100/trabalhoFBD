from decimal import Decimal

from psycopg_pool import ConnectionPool

from mercado.dto import Produto, ProdutoAlteracao, ProdutoNovo, ProdutoResumo
from mercado.erros import DadosInvalidos, NaoEncontrado, ReferenciaInvalida
from mercado.repositorios import ProdutoRepositorio
from mercado.servicos.base import transacao, validar_paginacao


class ProdutoServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def criar(self, novo: ProdutoNovo) -> Produto:
        with transacao(self.pool) as conn:
            return ProdutoRepositorio(conn).inserir(novo)

    def obter(self, id: int) -> Produto:
        with transacao(self.pool) as conn:
            prod = ProdutoRepositorio(conn).obter(id)
        if prod is None:
            raise NaoEncontrado("produto", id)
        return prod

    def listar(
        self,
        *,
        categoria_id: int | None = None,
        nome: str | None = None,
        preco_max: Decimal | None = None,
        apenas_abaixo_minimo: bool = False,
        limite: int = 20,
        pagina: int = 1,
    ) -> list[ProdutoResumo]:
        offset = validar_paginacao(limite, pagina)
        with transacao(self.pool) as conn:
            return ProdutoRepositorio(conn).buscar(
                categoria_id=categoria_id,
                nome=nome,
                preco_max=preco_max,
                apenas_abaixo_minimo=apenas_abaixo_minimo,
                limite=limite,
                offset=offset,
            )

    def atualizar(self, id: int, alteracao: ProdutoAlteracao) -> Produto:
        mudancas = alteracao.model_dump(exclude_unset=True)
        if not mudancas:
            raise DadosInvalidos("Informe ao menos um campo para atualizar")
        with transacao(self.pool) as conn:
            prod = ProdutoRepositorio(conn).atualizar(id, mudancas)
        if prod is None:
            raise NaoEncontrado("produto", id)
        return prod

    def remover(self, id: int) -> None:
        try:
            with transacao(self.pool) as conn:
                if not ProdutoRepositorio(conn).remover(id):
                    raise NaoEncontrado("produto", id)
        except ReferenciaInvalida as e:
            # a FK de lote é RESTRICT: produto com lotes não é removido em cascata
            raise ReferenciaInvalida(
                f"Produto {id} ainda possui lotes cadastrados"
            ) from e.__cause__
