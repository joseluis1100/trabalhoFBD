from psycopg import Connection, sql
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import Fornecedor, FornecedorNovo
from mercado.repositorios.base import clausula_where
from mercado.validacao import escapar_like


class FornecedorRepositorio:
    def __init__(self, conn: Connection):
        self.conn = conn
        self.rf = class_row(Fornecedor)

    def inserir(self, f: FornecedorNovo) -> Fornecedor:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(
                sql_de("forn_inserir"), {"cnpj": f.cnpj, "razao_social": f.razao_social}
            ).fetchone()

    def obter(self, id: int) -> Fornecedor | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("forn_por_id"), {"id": id}).fetchone()

    def obter_por_cnpj(self, cnpj: str) -> Fornecedor | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("forn_por_cnpj"), {"cnpj": cnpj}).fetchone()

    def id_por_cnpj(self, cnpj: str) -> int | None:
        linha = self.conn.execute(sql_de("forn_id_por_cnpj"), {"cnpj": cnpj}).fetchone()
        return None if linha is None else linha[0]

    def buscar(
        self,
        *,
        razao_social: str | None = None,
        cnpj: str | None = None,
        limite: int = 20,
        offset: int = 0,
    ) -> list[Fornecedor]:
        conds: list[sql.SQL] = []
        p: dict = {"lim": limite, "off": offset}
        if razao_social:
            conds.append(sql.SQL("razao_social ILIKE %(razao)s"))
            p["razao"] = "%" + escapar_like(razao_social) + "%"
        if cnpj:
            conds.append(sql.SQL("cnpj = %(cnpj)s"))
            p["cnpj"] = cnpj
        q = sql.SQL(
            "SELECT id, cnpj, razao_social FROM fornecedor"
            " WHERE {} ORDER BY razao_social, id LIMIT %(lim)s OFFSET %(off)s"
        ).format(clausula_where(conds))
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(q, p).fetchall()

    def atualizar(self, id: int, razao_social: str) -> Fornecedor | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(
                sql_de("forn_atualizar"), {"id": id, "razao_social": razao_social}
            ).fetchone()

    def remover(self, id: int) -> bool:
        cur = self.conn.execute(sql_de("forn_remover"), {"id": id})
        return cur.fetchone() is not None

    def listar_telefones(self, fornecedor_id: int) -> list[str]:
        linhas = self.conn.execute(
            sql_de("forn_tel_listar"), {"fornecedor_id": fornecedor_id}
        ).fetchall()
        return [linha[0] for linha in linhas]

    def adicionar_telefone(self, fornecedor_id: int, numero: str) -> None:
        self.conn.execute(
            sql_de("forn_tel_inserir"), {"fornecedor_id": fornecedor_id, "numero": numero}
        )

    def remover_telefone(self, fornecedor_id: int, numero: str) -> bool:
        cur = self.conn.execute(
            sql_de("forn_tel_remover"), {"fornecedor_id": fornecedor_id, "numero": numero}
        )
        return cur.fetchone() is not None

    def remover_todos_telefones(self, fornecedor_id: int) -> None:
        self.conn.execute(sql_de("forn_tel_remover_todos"), {"fornecedor_id": fornecedor_id})
