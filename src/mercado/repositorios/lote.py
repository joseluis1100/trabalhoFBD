from datetime import date

from psycopg import Connection, sql
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import Lote, LoteDetalhe
from mercado.repositorios.base import clausula_where


class LoteRepositorio:
    def __init__(self, conn: Connection):
        self.conn = conn
        self.rf = class_row(Lote)

    def obter(self, produto_id: int, num_lote: int) -> Lote | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(
                sql_de("lote_por_chave"), {"produto_id": produto_id, "num_lote": num_lote}
            ).fetchone()

    def bloquear(self, produto_id: int, num_lote: int) -> Lote | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(
                sql_de("lote_bloquear"), {"produto_id": produto_id, "num_lote": num_lote}
            ).fetchone()

    def inserir(self, produto_id: int, num_lote: int, data_validade: date, qtd: int) -> Lote:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(
                sql_de("lote_inserir"),
                {
                    "produto_id": produto_id,
                    "num_lote": num_lote,
                    "data_validade": data_validade,
                    "qtd": qtd,
                },
            ).fetchone()

    def ajustar_qtd(self, produto_id: int, num_lote: int, delta: int) -> Lote | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(
                sql_de("lote_ajustar_qtd"),
                {"produto_id": produto_id, "num_lote": num_lote, "delta": delta},
            ).fetchone()

    def buscar(
        self,
        *,
        produto_id: int | None = None,
        apenas_com_estoque: bool = False,
        vencendo_em_dias: int | None = None,
        limite: int = 20,
        offset: int = 0,
    ) -> list[LoteDetalhe]:
        conds: list[sql.SQL] = []
        p: dict = {"lim": limite, "off": offset}
        if produto_id is not None:
            conds.append(sql.SQL("l.produto_id = %(pid)s"))
            p["pid"] = produto_id
        if apenas_com_estoque:
            conds.append(sql.SQL("l.qtd > 0"))
        if vencendo_em_dias is not None:
            conds.append(
                sql.SQL("l.data_validade <= (CURRENT_DATE + %(dias)s * INTERVAL '1 day')::DATE")
            )
            p["dias"] = vencendo_em_dias
        q = sql.SQL(
            "SELECT l.produto_id, p.nome AS produto, c.nome AS categoria,"
            " l.num_lote, l.data_validade, l.qtd"
            " FROM lote l"
            " JOIN produto p ON p.id = l.produto_id"
            " JOIN categoria c ON c.id = p.categoria_id"
            " WHERE {}"
            " ORDER BY l.data_validade ASC, l.produto_id ASC, l.num_lote ASC"
            " LIMIT %(lim)s OFFSET %(off)s"
        ).format(clausula_where(conds))
        with self.conn.cursor(row_factory=class_row(LoteDetalhe)) as cur:
            return cur.execute(q, p).fetchall()
