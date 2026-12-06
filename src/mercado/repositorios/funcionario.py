from psycopg import Connection, sql
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import Funcionario, FuncionarioNovo
from mercado.repositorios.base import atualizar_campos, clausula_where
from mercado.validacao import escapar_like

EDITAVEIS = frozenset({"nome", "cargo", "escala", "gerente_id"})
COLUNAS = "id, cpf, nome, cargo, escala, gerente_id"


class FuncionarioRepositorio:
    def __init__(self, conn: Connection):
        self.conn = conn
        self.rf = class_row(Funcionario)

    def inserir(self, f: FuncionarioNovo, gerente_id: int | None) -> Funcionario:
        params = {
            "cpf": f.cpf,
            "nome": f.nome,
            "cargo": f.cargo,
            "escala": f.escala,
            "gerente_id": gerente_id,
        }
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("func_inserir"), params).fetchone()

    def obter(self, id: int) -> Funcionario | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("func_por_id"), {"id": id}).fetchone()

    def obter_por_cpf(self, cpf: str) -> Funcionario | None:
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(sql_de("func_por_cpf"), {"cpf": cpf}).fetchone()

    def id_por_cpf(self, cpf: str) -> int | None:
        linha = self.conn.execute(sql_de("func_id_por_cpf"), {"cpf": cpf}).fetchone()
        return None if linha is None else linha[0]

    def buscar(
        self,
        *,
        nome: str | None = None,
        cargo: str | None = None,
        escala: str | None = None,
        gerente_id: int | None = None,
        limite: int = 20,
        offset: int = 0,
    ) -> list[Funcionario]:
        conds: list[sql.SQL] = []
        p: dict = {"lim": limite, "off": offset}
        if nome:
            conds.append(sql.SQL("nome ILIKE %(nome)s"))
            p["nome"] = "%" + escapar_like(nome) + "%"
        if cargo:
            conds.append(sql.SQL("cargo ILIKE %(cargo)s"))
            p["cargo"] = "%" + escapar_like(cargo) + "%"
        if escala:
            # a coluna é do tipo ENUM: o filtro textual passa pelo cast para text
            conds.append(sql.SQL("escala::text ILIKE %(escala)s"))
            p["escala"] = "%" + escapar_like(escala) + "%"
        if gerente_id is not None:
            conds.append(sql.SQL("gerente_id = %(ger)s"))
            p["ger"] = gerente_id
        q = sql.SQL(
            "SELECT id, cpf, nome, cargo, escala, gerente_id FROM funcionario"
            " WHERE {} ORDER BY nome, id LIMIT %(lim)s OFFSET %(off)s"
        ).format(clausula_where(conds))
        with self.conn.cursor(row_factory=self.rf) as cur:
            return cur.execute(q, p).fetchall()

    def atualizar(self, id: int, mudancas: dict) -> Funcionario | None:
        return atualizar_campos(
            self.conn, "funcionario", id, mudancas, EDITAVEIS, COLUNAS, self.rf
        )

    def remover(self, id: int) -> bool:
        cur = self.conn.execute(sql_de("func_remover"), {"id": id})
        return cur.fetchone() is not None

    def listar_telefones(self, funcionario_id: int) -> list[str]:
        linhas = self.conn.execute(
            sql_de("func_tel_listar"), {"funcionario_id": funcionario_id}
        ).fetchall()
        return [linha[0] for linha in linhas]

    def adicionar_telefone(self, funcionario_id: int, numero: str) -> None:
        self.conn.execute(
            sql_de("func_tel_inserir"), {"funcionario_id": funcionario_id, "numero": numero}
        )

    def remover_telefone(self, funcionario_id: int, numero: str) -> bool:
        cur = self.conn.execute(
            sql_de("func_tel_remover"), {"funcionario_id": funcionario_id, "numero": numero}
        )
        return cur.fetchone() is not None

    def remover_todos_telefones(self, funcionario_id: int) -> None:
        self.conn.execute(sql_de("func_tel_remover_todos"), {"funcionario_id": funcionario_id})