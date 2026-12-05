"""Utilitários compartilhados para composição segura de SQL nos repositórios."""

from psycopg import Connection, sql
from psycopg.rows import RowFactory

from mercado.erros import DadosInvalidos


def atualizar_campos[T](
    conn: Connection,
    tabela: str,
    registro_id: int,
    mudancas: dict,
    editaveis: frozenset[str],
    colunas_retorno: str,
    rf: RowFactory[T],
) -> T | None:
    """Atualiza apenas as colunas informadas dentro da lista branca `editaveis`."""
    if not mudancas or mudancas.keys() - editaveis:
        raise DadosInvalidos("Campos inválidos para atualização")
    sets = sql.SQL(", ").join(
        sql.SQL("{} = {}").format(sql.Identifier(c), sql.Placeholder(c)) for c in mudancas
    )
    q = sql.SQL("UPDATE {} SET {} WHERE id = %(id)s RETURNING {}").format(
        sql.Identifier(tabela),
        sets,
        sql.SQL(colunas_retorno),
    )
    with conn.cursor(row_factory=rf) as cur:
        return cur.execute(q, {**mudancas, "id": registro_id}).fetchone()


def clausula_where(conds: list[sql.SQL]) -> sql.SQL:
    return sql.SQL(" AND ").join(conds) if conds else sql.SQL("TRUE")
