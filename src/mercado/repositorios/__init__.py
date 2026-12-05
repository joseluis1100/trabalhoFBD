"""Repositórios: só SQL e mapeamento. Recebem a conexão pronta; não abrem
conexão, não fazem COMMIT e não contêm regra de negócio."""

from mercado.repositorios.categoria import CategoriaRepositorio
from mercado.repositorios.fornecedor import FornecedorRepositorio
from mercado.repositorios.funcionario import FuncionarioRepositorio
from mercado.repositorios.lote import LoteRepositorio
from mercado.repositorios.movimentacao import MovimentacaoRepositorio
from mercado.repositorios.produto import ProdutoRepositorio
from mercado.repositorios.relatorio import RelatorioRepositorio

__all__ = [
    "CategoriaRepositorio",
    "FornecedorRepositorio",
    "FuncionarioRepositorio",
    "LoteRepositorio",
    "MovimentacaoRepositorio",
    "ProdutoRepositorio",
    "RelatorioRepositorio",
]
