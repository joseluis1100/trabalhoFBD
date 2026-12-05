from psycopg import Connection
from psycopg.rows import class_row

from mercado.consultas import sql_de
from mercado.dto import (
    AuditoriaMovimentacao,
    DesempenhoFornecedor,
    EscalaFuncionario,
    EstoqueBaixo,
    FornecedorCategoria,
    LoteValidade,
    PainelEstoque,
    PerdaOperacional,
    ProdutoAcimaMedia,
    RastreabilidadeProduto,
)
from mercado.validacao import escapar_like


class RelatorioRepositorio:
    """Relatórios executam consultas de negócio e devolvem estruturas próprias."""

    def __init__(self, conn: Connection):
        self.conn = conn

    def painel_estoque(self, categoria_id: int | None = None) -> list[PainelEstoque]:
        with self.conn.cursor(row_factory=class_row(PainelEstoque)) as cur:
            return cur.execute(
                sql_de("rel_painel_estoque"), {"categoria_id": categoria_id}
            ).fetchall()

    def auditoria(
        self, tipo_operacao: str | None = None, produto_id: int | None = None
    ) -> list[AuditoriaMovimentacao]:
        tipo = tipo_operacao.upper() if tipo_operacao else None
        with self.conn.cursor(row_factory=class_row(AuditoriaMovimentacao)) as cur:
            return cur.execute(
                sql_de("rel_auditoria"),
                {"tipo_operacao": tipo, "produto_id": produto_id},
            ).fetchall()

    def validade(
        self, dias: int = 45, incluir_vencidos: bool = False
    ) -> list[LoteValidade]:
        with self.conn.cursor(row_factory=class_row(LoteValidade)) as cur:
            return cur.execute(
                sql_de("rel_validade"),
                {"dias": dias, "incluir_vencidos": incluir_vencidos},
            ).fetchall()

    def rastreabilidade(self, produto_id: int) -> list[RastreabilidadeProduto]:
        with self.conn.cursor(row_factory=class_row(RastreabilidadeProduto)) as cur:
            return cur.execute(
                sql_de("rel_rastreabilidade"), {"produto_id": produto_id}
            ).fetchall()

    def estoque_baixo(self, categoria_id: int | None = None) -> list[EstoqueBaixo]:
        with self.conn.cursor(row_factory=class_row(EstoqueBaixo)) as cur:
            return cur.execute(
                sql_de("rel_estoque_baixo"), {"categoria_id": categoria_id}
            ).fetchall()

    def fornecedores_por_categoria(self, categoria: str) -> list[FornecedorCategoria]:
        with self.conn.cursor(row_factory=class_row(FornecedorCategoria)) as cur:
            return cur.execute(
                sql_de("rel_fornecedores_categoria"), {"categoria": categoria}
            ).fetchall()

    def desempenho_fornecedores(self, min_entregas: int = 0) -> list[DesempenhoFornecedor]:
        with self.conn.cursor(row_factory=class_row(DesempenhoFornecedor)) as cur:
            return cur.execute(
                sql_de("rel_fornecedores"), {"min_entregas": min_entregas}
            ).fetchall()

    def acima_media(self, min_estoque: int = 1) -> list[ProdutoAcimaMedia]:
        with self.conn.cursor(row_factory=class_row(ProdutoAcimaMedia)) as cur:
            return cur.execute(
                sql_de("rel_acima_media"), {"min_estoque": min_estoque}
            ).fetchall()

    def perdas(self) -> list[PerdaOperacional]:
        with self.conn.cursor(row_factory=class_row(PerdaOperacional)) as cur:
            return cur.execute(sql_de("rel_perdas")).fetchall()

    def escalas(self, termo_escala: str = "Sábado") -> list[EscalaFuncionario]:
        with self.conn.cursor(row_factory=class_row(EscalaFuncionario)) as cur:
            return cur.execute(
                sql_de("rel_escalas"),
                {"escala_padrao": "%" + escapar_like(termo_escala) + "%"},
            ).fetchall()
