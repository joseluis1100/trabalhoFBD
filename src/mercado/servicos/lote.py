from psycopg_pool import ConnectionPool

from mercado.dto import Lote, LoteDetalhe
from mercado.erros import DadosInvalidos, NaoEncontrado
from mercado.repositorios import LoteRepositorio
from mercado.servicos.base import transacao, validar_paginacao


class LoteServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def obter(self, produto_id: int, num_lote: int) -> Lote:
        with transacao(self.pool) as conn:
            lote = LoteRepositorio(conn).obter(produto_id, num_lote)
        if lote is None:
            raise NaoEncontrado("lote", f"produto {produto_id}, lote {num_lote}")
        return lote

    def listar(
        self,
        *,
        produto_id: int | None = None,
        apenas_com_estoque: bool = False,
        vencendo_em_dias: int | None = None,
        limite: int = 20,
        pagina: int = 1,
    ) -> list[LoteDetalhe]:
        if vencendo_em_dias is not None and vencendo_em_dias < 0:
            raise DadosInvalidos("O número de dias para vencimento não pode ser negativo")
        offset = validar_paginacao(limite, pagina)
        with transacao(self.pool) as conn:
            return LoteRepositorio(conn).buscar(
                produto_id=produto_id,
                apenas_com_estoque=apenas_com_estoque,
                vencendo_em_dias=vencendo_em_dias,
                limite=limite,
                offset=offset,
            )
