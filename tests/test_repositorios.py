from decimal import Decimal

from mercado.repositorios import (
    CategoriaRepositorio,
    FornecedorRepositorio,
    FuncionarioRepositorio,
    LoteRepositorio,
    MovimentacaoRepositorio,
    ProdutoRepositorio,
)


def test_obter_entidades_por_id_e_chave_natural(conn):
    cat = CategoriaRepositorio(conn).obter(1)
    forn = FornecedorRepositorio(conn).obter_por_cnpj("11111111000111")
    func = FuncionarioRepositorio(conn).obter_por_cpf("11111111111")
    prod = ProdutoRepositorio(conn).obter(1)
    assert cat.nome == "Alimentos"
    assert forn.id == 1
    assert func.nome == "Ana Paula Silva"
    assert prod.preco == Decimal("26.78")


def test_obter_inexistente_devolve_none(conn):
    assert CategoriaRepositorio(conn).obter(999) is None
    assert FornecedorRepositorio(conn).id_por_cnpj("12345678000199") is None
    assert FuncionarioRepositorio(conn).id_por_cpf("12345678900") is None
    assert ProdutoRepositorio(conn).obter(999) is None


def test_buscar_produtos_filtra_e_pagina_no_banco(conn):
    repo = ProdutoRepositorio(conn)
    pag1 = repo.buscar(limite=4, offset=0)
    pag2 = repo.buscar(limite=4, offset=4)
    assert len(pag1) == 4 and len(pag2) == 4
    assert {p.id for p in pag1}.isdisjoint({p.id for p in pag2})
    alimentos = repo.buscar(categoria_id=1)
    assert {p.nome for p in alimentos} == {"Arroz Parboilizado 5kg", "Feijão Carioca 1kg"}


def test_buscar_trata_curinga_como_literal(conn):
    assert ProdutoRepositorio(conn).buscar(nome="%") == []
    assert CategoriaRepositorio(conn).buscar(nome="_") == []


def test_lote_e_movimentacao_transacao_revertida(conn):
    lotes = LoteRepositorio(conn)
    assert lotes.obter(1, 101).qtd == 100
    atualizado = lotes.ajustar_qtd(1, 101, -10)
    assert atualizado.qtd == 90
    mov = MovimentacaoRepositorio(conn).obter(1)
    assert mov.tipo_operacao == "ENTRADA"
