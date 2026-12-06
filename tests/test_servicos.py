from datetime import date, timedelta
from decimal import Decimal

import pytest

from mercado.dto import (
    CategoriaAlteracao,
    CategoriaNova,
    EntradaNova,
    FornecedorAlteracao,
    FornecedorNovo,
    FornecedorRef,
    FuncionarioAlteracao,
    FuncionarioNovo,
    FuncionarioRef,
    ItemVenda,
    ProdutoAlteracao,
    ProdutoNovo,
    SaidaNova,
    TelefoneNovo,
    VendaNova,
)
from mercado.erros import (
    DadosInvalidos,
    Duplicidade,
    NaoEncontrado,
    ReferenciaInvalida,
    RegraViolada,
)

LUCAS = FuncionarioNovo(
    cpf="52998224725",
    nome="Lucas Silva",
    cargo="Operador de Caixa",
    escala="5x2 (Seg a Sex)",
    gerente=FuncionarioRef(cpf="11111111111"),
    telefones=["85988887777"],
)

ATACADO = FornecedorNovo(
    cnpj="11222333000181",
    razao_social="Atacado Central Ltda",
    telefones=["8533334444"],
)


# ------------------------------------------------------------------ CRUD 4 entidades
def test_crud_categoria(servicos):
    cat = servicos.categorias.criar(CategoriaNova(nome="Congelados"))
    assert cat.id == 11
    assert servicos.categorias.obter(cat.id).nome == "Congelados"
    atualizada = servicos.categorias.atualizar(
        cat.id, CategoriaAlteracao(nome="Massas e Congelados")
    )
    assert atualizada.nome == "Massas e Congelados"
    servicos.categorias.remover(cat.id)
    with pytest.raises(NaoEncontrado):
        servicos.categorias.obter(cat.id)


def test_crud_fornecedor_por_id_e_cnpj(servicos):
    forn = servicos.fornecedores.criar(ATACADO)
    assert forn.id == 11
    assert servicos.fornecedores.obter(FornecedorRef(cnpj="11.222.333/0001-81")) == forn
    assert servicos.fornecedores.listar_telefones(FornecedorRef(id=11)) == ["8533334444"]
    atualizado = servicos.fornecedores.atualizar(
        FornecedorRef(cnpj="11222333000181"),
        FornecedorAlteracao(razao_social="Atacado Central S.A."),
    )
    assert atualizado.razao_social == "Atacado Central S.A."
    servicos.fornecedores.adicionar_telefone(
        FornecedorRef(id=11), TelefoneNovo(numero="85999990001")
    )
    assert servicos.fornecedores.listar_telefones(FornecedorRef(id=11)) == [
        "8533334444",
        "85999990001",
    ]
    servicos.fornecedores.remover(FornecedorRef(id=11))
    with pytest.raises(NaoEncontrado):
        servicos.fornecedores.obter(FornecedorRef(id=11))


def test_crud_funcionario_e_remocao_gerente(servicos):
    func = servicos.funcionarios.criar(LUCAS)
    assert func.id == 11 and func.gerente_id == 1
    assert servicos.funcionarios.obter(FuncionarioRef(cpf="529.982.247-25")) == func
    atualizado = servicos.funcionarios.atualizar(
        FuncionarioRef(id=11),
        FuncionarioAlteracao(cargo="Supervisor", gerente=None),
    )
    assert atualizado.cargo == "Supervisor" and atualizado.gerente_id is None
    servicos.funcionarios.remover(FuncionarioRef(cpf="52998224725"))
    with pytest.raises(NaoEncontrado):
        servicos.funcionarios.obter(FuncionarioRef(id=11))


def test_crud_produto_e_atualizacao_parcial(servicos):
    prod = servicos.produtos.criar(
        ProdutoNovo(nome="Café Torrado 500g", categoria_id=1, estoque_minimo=15, preco="18.90")
    )
    assert prod.id == 12
    atualizado = servicos.produtos.atualizar(prod.id, ProdutoAlteracao(preco="21.50"))
    assert atualizado.preco == Decimal("21.50")
    assert atualizado.estoque_minimo == 15
    servicos.produtos.remover(prod.id)
    with pytest.raises(NaoEncontrado):
        servicos.produtos.obter(prod.id)


def test_remocao_recusada_nao_apaga_telefones(servicos):
    # fornecedor 1 tem telefones e entradas: a exclusão falha e a transação
    # inteira é desfeita, inclusive a remoção explícita dos telefones
    antes = servicos.fornecedores.listar_telefones(FornecedorRef(id=1))
    assert antes
    with pytest.raises(ReferenciaInvalida):
        servicos.fornecedores.remover(FornecedorRef(id=1))
    assert servicos.fornecedores.listar_telefones(FornecedorRef(id=1)) == antes
    assert servicos.fornecedores.obter(FornecedorRef(id=1)).id == 1


# ------------------------------------------------------------------ tradução de erros
def test_traducao_erros_integridade(servicos):
    with pytest.raises(Duplicidade, match="Já existe categoria com este nome"):
        servicos.categorias.criar(CategoriaNova(nome="Alimentos"))
    with pytest.raises(Duplicidade, match="Já existe fornecedor com este CNPJ"):
        servicos.fornecedores.criar(ATACADO.model_copy(update={"cnpj": "11111111000111"}))
    with pytest.raises(Duplicidade, match="Já existe funcionário com este CPF"):
        servicos.funcionarios.criar(LUCAS.model_copy(update={"cpf": "11111111111"}))
    with pytest.raises(ReferenciaInvalida, match="Categoria informada não existe"):
        servicos.produtos.criar(ProdutoNovo(nome="Item X", categoria_id=999, preco="10.00"))
    with pytest.raises(ReferenciaInvalida, match="produtos vinculados"):
        servicos.categorias.remover(1)
    with pytest.raises(ReferenciaInvalida, match="entradas registradas"):
        servicos.fornecedores.remover(FornecedorRef(id=1))
    with pytest.raises(ReferenciaInvalida, match="movimentações registradas"):
        servicos.funcionarios.remover(FuncionarioRef(id=3))
    with pytest.raises(ReferenciaInvalida, match="lotes cadastrados"):
        servicos.produtos.remover(1)
    with pytest.raises(DadosInvalidos, match="gerenciar a si mesmo"):
        servicos.funcionarios.atualizar(
            FuncionarioRef(id=1), FuncionarioAlteracao(gerente=FuncionarioRef(id=1))
        )


# ------------------------------------------------------------------ operações transacionais
def test_entrada_cria_lote_novo_e_reabastece_existente(servicos):
    validade_futura = date.today() + timedelta(days=90)
    m1 = servicos.movimentacoes.registrar_entrada(
        EntradaNova(
            funcionario=FuncionarioRef(cpf="33333333333"),
            fornecedor=FornecedorRef(cnpj="33333333000133"),
            produto_id=11,
            num_lote=201,
            nota_fiscal=3099,
            qtd=40,
            data_validade=validade_futura,
        )
    )
    assert m1.estoque_lote_atual == 40
    assert servicos.lotes.obter(11, 201).qtd == 40

    m2 = servicos.movimentacoes.registrar_entrada(
        EntradaNova(
            funcionario=FuncionarioRef(id=3),
            fornecedor=FornecedorRef(id=3),
            produto_id=11,
            num_lote=201,
            nota_fiscal=3100,
            qtd=15,
        )
    )
    assert m2.estoque_lote_atual == 55


def test_entrada_com_nf_duplicada_reverte_estoque_do_lote(servicos):
    qtd_antes = servicos.lotes.obter(1, 101).qtd
    movs_antes = len(servicos.movimentacoes.listar(limite=100))
    with pytest.raises(Duplicidade, match="Nota fiscal já registrada"):
        servicos.movimentacoes.registrar_entrada(
            EntradaNova(
                funcionario=FuncionarioRef(id=3),
                fornecedor=FornecedorRef(id=1),
                produto_id=1,
                num_lote=101,
                nota_fiscal=1001,  # já existe para o fornecedor 1
                qtd=20,
            )
        )
    assert servicos.lotes.obter(1, 101).qtd == qtd_antes
    assert len(servicos.movimentacoes.listar(limite=100)) == movs_antes


def test_entrada_lote_vencido_rejeitada(servicos):
    with pytest.raises(RegraViolada, match="lote já vencido"):
        servicos.movimentacoes.registrar_entrada(
            EntradaNova(
                funcionario=FuncionarioRef(id=3),
                fornecedor=FornecedorRef(id=1),
                produto_id=11,
                num_lote=202,
                nota_fiscal=9999,
                qtd=10,
                data_validade=date.today() - timedelta(days=1),
            )
        )
    with pytest.raises(NaoEncontrado):
        servicos.lotes.obter(11, 202)


def test_saida_bloqueia_venda_de_lote_vencido_mas_permite_baixa_por_perda(servicos):
    # lote 112 do produto 2 está vencido nos dados iniciais (qtd 10)
    with pytest.raises(RegraViolada, match="venda não permitida"):
        servicos.movimentacoes.registrar_saida(
            SaidaNova(
                funcionario=FuncionarioRef(id=2),
                produto_id=2,
                num_lote=112,
                qtd=2,
                motivo_baixa="Venda ao consumidor",
            )
        )
    assert servicos.lotes.obter(2, 112).qtd == 10

    baixa = servicos.movimentacoes.registrar_saida(
        SaidaNova(
            funcionario=FuncionarioRef(id=10),
            produto_id=2,
            num_lote=112,
            qtd=10,
            motivo_baixa="Produto vencido / Descarte",
        )
    )
    assert baixa.estoque_lote_atual == 0


def test_venda_transacional_sucesso_e_rollback_total_em_falha(servicos):
    # Caso de falha no 2º item: 1º item válido não pode alterar estoque nem gravar movimentação
    qtd_lote_101_antes = servicos.lotes.obter(1, 101).qtd
    qtd_lote_106_antes = servicos.lotes.obter(5, 106).qtd
    movs_antes = len(servicos.movimentacoes.listar(limite=100))

    with pytest.raises(RegraViolada, match="Estoque insuficiente"):
        servicos.movimentacoes.registrar_venda(
            VendaNova(
                funcionario=FuncionarioRef(id=2),
                itens=[
                    ItemVenda(produto_id=1, num_lote=101, qtd=5),
                    ItemVenda(produto_id=5, num_lote=106, qtd=999),  # excede estoque (8)
                ],
            )
        )

    assert servicos.lotes.obter(1, 101).qtd == qtd_lote_101_antes
    assert servicos.lotes.obter(5, 106).qtd == qtd_lote_106_antes
    assert len(servicos.movimentacoes.listar(limite=100)) == movs_antes

    # Caso de sucesso: atualiza ambos os lotes e grava 2 saídas atomicamente
    venda = servicos.movimentacoes.registrar_venda(
        VendaNova(
            funcionario=FuncionarioRef(cpf="22222222222"),
            itens=[
                ItemVenda(produto_id=1, num_lote=101, qtd=5),
                ItemVenda(produto_id=5, num_lote=106, qtd=3),
            ],
        )
    )
    assert (venda.total_itens, venda.total_unidades) == (2, 8)
    assert servicos.lotes.obter(1, 101).qtd == qtd_lote_101_antes - 5
    assert servicos.lotes.obter(5, 106).qtd == qtd_lote_106_antes - 3
    assert len(servicos.movimentacoes.listar(limite=100)) == movs_antes + 2


# ------------------------------------------------------------------ relatórios
def test_relatorios_visoes_e_consultas_tp2(servicos):
    painel = {p.produto_id: p for p in servicos.relatorios.painel_estoque()}
    assert painel[11].status_abastecimento == "SEM ESTOQUE"
    assert painel[5].status_abastecimento == "ESTOQUE CRÍTICO (ABAIXO DO MÍNIMO)"
    assert painel[2].status_validade == "ATENÇÃO: LOTE VENCIDO DETECTADO"

    auditoria = servicos.relatorios.auditoria()
    assert len(auditoria) == 22

    # LEFT JOIN + GROUP BY + HAVING: estoque baixo (inclui produto 11 sem lote e produto 5)
    baixo = servicos.relatorios.estoque_baixo()
    assert [(b.produto_id, b.estoque_total_atual, b.deficit_reposicao) for b in baixo] == [
        (11, 0, 20),
        (5, 8, 2),
    ]

    # LEFT JOIN + GROUP BY + HAVING: desempenho de fornecedores
    todos_forn = servicos.relatorios.desempenho_fornecedores(min_entregas=0)
    assert len(todos_forn) == 10
    assert any(f.id == 9 and f.total_entregas_realizadas == 0 for f in todos_forn)
    ativos_forn = servicos.relatorios.desempenho_fornecedores(min_entregas=1)
    assert len(ativos_forn) == 9

    assert len(servicos.relatorios.validade(dias=45)) >= 5
    assert len(servicos.relatorios.rastreabilidade(1)) == 3
    forns_alimentos = servicos.relatorios.fornecedores_por_categoria("Alimentos")
    assert {f.id for f in forns_alimentos} == {1}
    assert len(forns_alimentos) == 2  # fornecedor 1 possui dois telefones cadastrados
    assert len(servicos.relatorios.acima_media()) >= 2
    assert len(servicos.relatorios.perdas()) == 1
    assert len(servicos.relatorios.escalas("Sábado")) >= 4
