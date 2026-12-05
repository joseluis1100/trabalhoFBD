from datetime import datetime

from psycopg import Connection, sql
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import AuditoriaMovimentacao
from mercado.repositorios.base import clausula_where


class MovimentacaoRepositorio:
    def __init__(self, conn: Connection):
        self.conn = conn

    def inserir_movimentacao(
        self, funcionario_id: int, produto_id: int, num_lote: int, qtd_movimentada: int
    ) -> tuple[int, datetime]:
        return self.conn.execute(
            sql_de("mov_inserir"),
            {
                "funcionario_id": funcionario_id,
                "produto_id": produto_id,
                "num_lote": num_lote,
                "qtd_movimentada": qtd_movimentada,
            },
        ).fetchone()

    def inserir_entrada(
        self, movimentacao_id: int, fornecedor_id: int, nota_fiscal: int
    ) -> None:
        self.conn.execute(
            sql_de("mov_inserir_entrada"),
            {
                "movimentacao_id": movimentacao_id,
                "fornecedor_id": fornecedor_id,
                "nota_fiscal": nota_fiscal,
            },
        )

    def inserir_saida(self, movimentacao_id: int, motivo_baixa: str) -> None:
        self.conn.execute(
            sql_de("mov_inserir_saida"),
            {"movimentacao_id": movimentacao_id, "motivo_baixa": motivo_baixa},
        )

    def obter(self, id: int) -> AuditoriaMovimentacao | None:
        with self.conn.cursor(row_factory=class_row(AuditoriaMovimentacao)) as cur:
            return cur.execute(sql_de("mov_por_id"), {"id": id}).fetchone()

    def buscar(
        self,
        *,
        tipo_operacao: str | None = None,
        produto_id: int | None = None,
        funcionario_id: int | None = None,
        limite: int = 20,
        offset: int = 0,
    ) -> list[AuditoriaMovimentacao]:
        conds: list[sql.SQL] = []
        p: dict = {"lim": limite, "off": offset}
        if tipo_operacao:
            conds.append(sql.SQL("tipo_operacao = %(tipo)s"))
            p["tipo"] = tipo_operacao.upper()
        if produto_id is not None:
            conds.append(sql.SQL("produto_id = %(pid)s"))
            p["pid"] = produto_id
        if funcionario_id is not None:
            conds.append(sql.SQL("funcionario_id = %(fid)s"))
            p["fid"] = funcionario_id
        q = sql.SQL(
            "SELECT id_mov, data_hora, tipo_operacao, produto_id, produto, categoria,"
            " lote, validade_lote, qtd_movimentada, valor_financeiro_estimado,"
            " detalhe_origem_destino, funcionario_id, operador_responsavel, cargo_operador"
            " FROM vw_auditoria_movimentacoes"
            " WHERE {} ORDER BY data_hora DESC, id_mov DESC LIMIT %(lim)s OFFSET %(off)s"
        ).format(clausula_where(conds))
        with self.conn.cursor(row_factory=class_row(AuditoriaMovimentacao)) as cur:
            return cur.execute(q, p).fetchall()
