from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection, errors
from psycopg_pool import ConnectionPool

from mercado.dto import FornecedorRef, FuncionarioRef
from mercado.erros import DadosInvalidos, NaoEncontrado, traduzir
from mercado.repositorios import FornecedorRepositorio, FuncionarioRepositorio

LIMITE_MAXIMO = 100


@contextmanager
def transacao(pool: ConnectionPool) -> Iterator[Connection]:
    """Empresta uma conexão do pool e abre uma transação.

    COMMIT na saída normal; ROLLBACK em qualquer exceção. Violações de
    integridade e dados inválidos viram exceções de domínio.
    """
    try:
        with pool.connection() as conn, conn.transaction():
            yield conn
    except (errors.IntegrityError, errors.DataError) as e:
        raise traduzir(e) from e


def validar_paginacao(limite: int, pagina: int) -> int:
    if not 1 <= limite <= LIMITE_MAXIMO or pagina < 1:
        raise DadosInvalidos(f"Use limite entre 1 e {LIMITE_MAXIMO} e página a partir de 1")
    return (pagina - 1) * limite


def id_funcionario(conn: Connection, ref: FuncionarioRef) -> int:
    """Converte a referência (id ou CPF) no id, conferindo que o funcionário existe."""
    repo = FuncionarioRepositorio(conn)
    if ref.cpf is not None:
        fid = repo.id_por_cpf(ref.cpf)
    else:
        fid = ref.id if repo.obter(ref.id) is not None else None
    if fid is None:
        raise NaoEncontrado("funcionário", ref.descricao())
    return fid


def id_fornecedor(conn: Connection, ref: FornecedorRef) -> int:
    """Converte a referência (id ou CNPJ) no id, conferindo que o fornecedor existe."""
    repo = FornecedorRepositorio(conn)
    if ref.cnpj is not None:
        forn_id = repo.id_por_cnpj(ref.cnpj)
    else:
        forn_id = ref.id if repo.obter(ref.id) is not None else None
    if forn_id is None:
        raise NaoEncontrado("fornecedor", ref.descricao())
    return forn_id
