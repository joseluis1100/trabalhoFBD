"""Serviços: regras de negócio e fronteira das transações.

Cada método obtém uma conexão do pool e abre a transação; os repositórios
usados no mesmo bloco compartilham essa transação.
"""

from psycopg_pool import ConnectionPool

from mercado.servicos.categoria import CategoriaServico
from mercado.servicos.fornecedor import FornecedorServico
from mercado.servicos.funcionario import FuncionarioServico
from mercado.servicos.lote import LoteServico
from mercado.servicos.movimentacao import MovimentacaoServico
from mercado.servicos.produto import ProdutoServico
from mercado.servicos.relatorio import RelatorioServico


class Servicos:
    """Ponto único de montagem, usado pela CLI e pela API."""

    def __init__(self, pool: ConnectionPool):
        self.categorias = CategoriaServico(pool)
        self.fornecedores = FornecedorServico(pool)
        self.funcionarios = FuncionarioServico(pool)
        self.produtos = ProdutoServico(pool)
        self.lotes = LoteServico(pool)
        self.movimentacoes = MovimentacaoServico(pool)
        self.relatorios = RelatorioServico(pool)


__all__ = [
    "CategoriaServico",
    "FornecedorServico",
    "FuncionarioServico",
    "LoteServico",
    "MovimentacaoServico",
    "ProdutoServico",
    "RelatorioServico",
    "Servicos",
]
