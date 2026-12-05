from psycopg import Connection, sql
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import Categoria, CategoriaNova
from mercado.repositorios.base import clausula_where
from mercado.validacao import escapar_like


class CategoriaRepositorio:
    def __init__(self, conn: Connection):
        self.conn = conn
        self.rf = class_row(Categoria)

    def inserir(self, c: CategoriaNova) -> Categoria:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("cat_inserir"), c.model_dump()).fetchone()

    def obter(self, id: int) -> Categoria | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("cat_por_id"), {"id": id}).fetchone()

    def buscar(
        self,
        *,
        nome: str | None = None,
        limite: int = 20,
        offset: int = 0,
    ) -> list[Categoria]:
        conds: list[sql.SQL] = []
        p: dict = {"lim": limite, "off": offset}
        if nome:
            conds.append(sql.SQL("nome ILIKE %(nome)s"))
            p["nome"] = "%" + escapar_like(nome) + "%"
        q = sql.SQL(
            "SELECT id, nome FROM categoria WHERE {} ORDER BY id LIMIT %(lim)s OFFSET %(off)s"
        ).format(clausula_where(conds))
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(q, p).fetchall()

    def atualizar(self, id: int, nome: str) -> Categoria | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("cat_atualizar"), {"id": id, "nome": nome}).fetchone()

    def remover(self, id: int) -> bool:
        cur = self.conn.execute(sql_de("cat_remover"), {"id": id})
        return cur.fetchone() is not None
