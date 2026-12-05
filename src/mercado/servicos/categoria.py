from psycopg_pool import ConnectionPool

from mercado.dto import Categoria, CategoriaAlteracao, CategoriaNova
from mercado.erros import NaoEncontrado, ReferenciaInvalida
from mercado.repositorios import CategoriaRepositorio
from mercado.servicos.base import transacao, validar_paginacao


class CategoriaServico:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def criar(self, nova: CategoriaNova) -> Categoria:
        with transacao(self.pool) as conn:
            return CategoriaRepositorio(conn).inserir(nova)

    def obter(self, id: int) -> Categoria:
        with transacao(self.pool) as conn:
            cat = CategoriaRepositorio(conn).obter(id)
        if cat is None:
            raise NaoEncontrado("categoria", id)
        return cat

    def listar(
        self, *, nome: str | None = None, limite: int = 20, pagina: int = 1
    ) -> list[Categoria]:
        offset = validar_paginacao(limite, pagina)
        with transacao(self.pool) as conn:
            return CategoriaRepositorio(conn).buscar(nome=nome, limite=limite, offset=offset)

    def atualizar(self, id: int, alteracao: CategoriaAlteracao) -> Categoria:
        with transacao(self.pool) as conn:
            cat = CategoriaRepositorio(conn).atualizar(id, alteracao.nome)
        if cat is None:
            raise NaoEncontrado("categoria", id)
        return cat

    def remover(self, id: int) -> None:
        try:
            with transacao(self.pool) as conn:
                if not CategoriaRepositorio(conn).remover(id):
                    raise NaoEncontrado("categoria", id)
        except ReferenciaInvalida as e:
            raise ReferenciaInvalida(
                f"Categoria {id} ainda possui produtos vinculados"
            ) from e.__cause__
