from decimal import Decimal

from psycopg import Connection, sql
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import Produto, ProdutoAlteracao, ProdutoNovo, ProdutoResumo
from mercado.repositorios.base import atualizar_campos, clausula_where
from mercado.validacao import escapar_like

EDITAVEIS = frozenset(ProdutoAlteracao.model_fields)
COLUNAS = "id, categoria_id, nome, estoque_minimo, preco"


class ProdutoRepositorio:
    def __init__(self, conn: Connection):
        self.conn = conn
        self.rf = class_row(Produto)

    def inserir(self, p: ProdutoNovo) -> Produto:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("prod_inserir"), p.model_dump()).fetchone()

    def obter(self, id: int) -> Produto | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("prod_por_id"), {"id": id}).fetchone()

    def buscar(
        self,
        *,
        categoria_id: int | None = None,
        nome: str | None = None,
        preco_max: Decimal | None = None,
        apenas_abaixo_minimo: bool = False,
        limite: int = 20,
        offset: int = 0,
    ) -> list[ProdutoResumo]:
        conds: list[sql.SQL] = []
        p: dict = {"lim": limite, "off": offset}
        if categoria_id is not None:
            conds.append(sql.SQL("categoria_id = %(cat)s"))
            p["cat"] = categoria_id
        if nome:
            conds.append(sql.SQL("produto ILIKE %(nome)s"))
            p["nome"] = "%" + escapar_like(nome) + "%"
        if preco_max is not None:
            conds.append(sql.SQL("preco_unitario <= %(pmax)s"))
            p["pmax"] = preco_max
        if apenas_abaixo_minimo:
            conds.append(sql.SQL("estoque_total_atual < estoque_minimo"))
        q = sql.SQL(
            "SELECT produto_id AS id, produto AS nome, categoria_id, categoria,"
            " preco_unitario AS preco, estoque_minimo,"
            " estoque_total_atual AS estoque_atual"
            " FROM vw_painel_geral_estoque WHERE {}"
            " ORDER BY produto, produto_id LIMIT %(lim)s OFFSET %(off)s"
        ).format(clausula_where(conds))
        with self.conn.cursor(row_factory=class_row(ProdutoResumo)) as cur:
            return cur.execute(q, p).fetchall()

    def atualizar(self, id: int, mudancas: dict) -> Produto | None:
        return atualizar_campos(
            self.conn, "produto", id, mudancas, EDITAVEIS, COLUNAS, self.rf
        )

    def remover(self, id: int) -> bool:
        cur = self.conn.execute(sql_de("prod_remover"), {"id": id})
        return cur.fetchone() is not None
