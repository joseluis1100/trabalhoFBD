from decimal import Decimal

import pytest
from pydantic import ValidationError

from mercado.dto import (
    FornecedorNovo,
    FornecedorRef,
    FuncionarioAlteracao,
    FuncionarioNovo,
    FuncionarioRef,
    ProdutoNovo,
    VendaNova,
)
from mercado.mensagens import mensagens
from mercado.validacao import (
    escapar_like,
    normalizar_cnpj,
    normalizar_cpf,
    normalizar_decimal,
    normalizar_telefone,
    validar_cnpj,
    validar_cpf,
)


def test_validar_cpf_remove_mascara():
    assert validar_cpf("529.982.247-25") == "52998224725"


@pytest.mark.parametrize("cpf", ["123", "11111111111", "52998224724"])
def test_validar_cpf_rejeita(cpf):
    with pytest.raises(ValueError):
        validar_cpf(cpf)


def test_normalizar_cpf_aceita_cpf_referencia():
    assert normalizar_cpf("111.111.111-11") == "11111111111"


def test_validar_cnpj_remove_mascara():
    assert validar_cnpj("11.222.333/0001-81") == "11222333000181"


@pytest.mark.parametrize("cnpj", ["123", "11111111111111", "11222333000182"])
def test_validar_cnpj_rejeita(cnpj):
    with pytest.raises(ValueError):
        validar_cnpj(cnpj)


def test_normalizar_cnpj_aceita_cnpj_referencia():
    assert normalizar_cnpj("11.111.111/0001-11") == "11111111000111"


def test_normalizar_telefone():
    assert normalizar_telefone("(85) 99999-1234") == "85999991234"
    with pytest.raises(ValueError):
        normalizar_telefone("1234")


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("1.200,50", "1200.50"), ("25,50", "25.50"), (" 30.00 ", "30.00")],
)
def test_normalizar_decimal(texto, esperado):
    assert normalizar_decimal(texto) == esperado


def test_escapar_like():
    assert escapar_like("50%_a") == "50\\%\\_a"


def test_modelo_reune_erros_em_portugues():
    with pytest.raises(ValidationError) as exc:
        ProdutoNovo(nome="", categoria_id="x", estoque_minimo=-1, preco="-5")
    assert mensagens(exc.value.errors()) == [
        "nome: não pode ficar vazio",
        "categoria_id: número inteiro inválido",
        "estoque_minimo: deve ser maior ou igual a 0",
        "preco: deve ser maior que 0",
    ]


def test_funcionario_e_fornecedor_validam_documentos():
    f = FuncionarioNovo(
        cpf="529.982.247-25",
        nome=" Lucas Silva ",
        cargo="Caixa",
        escala="5x2 (Seg a Sex)",
        telefones=["(85) 98888-7777"],
    )
    forn = FornecedorNovo(cnpj="11.222.333/0001-81", razao_social=" Atacado Central ")
    assert (f.cpf, f.nome, f.telefones) == ("52998224725", "Lucas Silva", ["85988887777"])
    assert (forn.cnpj, forn.razao_social) == ("11222333000181", "Atacado Central")


def test_escala_aceita_somente_o_dominio_fixo():
    with pytest.raises(ValidationError) as exc:
        FuncionarioNovo(
            cpf="529.982.247-25", nome="Lucas", cargo="Caixa", escala="5x2"
        )
    texto = mensagens(exc.value.errors())
    assert texto[0].startswith("escala: valores aceitos:")
    assert "'6x1 (com Sábados)'" in texto[0] and " ou " in texto[0]


def test_produto_converte_preco_decimal():
    p = ProdutoNovo(nome=" Café 500g ", categoria_id="1", estoque_minimo="5", preco="18.90")
    assert (p.nome, p.categoria_id, p.estoque_minimo, p.preco) == (
        "Café 500g",
        1,
        5,
        Decimal("18.90"),
    )


@pytest.mark.parametrize("dados", [{}, {"id": 1, "cpf": "11111111111"}])
def test_referencia_func_exige_exatamente_um(dados):
    with pytest.raises(ValidationError) as exc:
        FuncionarioRef(**dados)
    assert "informe o id ou o CPF do funcionário" in mensagens(exc.value.errors())[0]


@pytest.mark.parametrize("dados", [{}, {"id": 1, "cnpj": "11111111000111"}])
def test_referencia_forn_exige_exatamente_um(dados):
    with pytest.raises(ValidationError) as exc:
        FornecedorRef(**dados)
    assert "informe o id ou o CNPJ do fornecedor" in mensagens(exc.value.errors())[0]


def test_venda_exige_ao_menos_um_item():
    with pytest.raises(ValidationError) as exc:
        VendaNova(funcionario=FuncionarioRef(id=2), itens=[])
    assert "itens: deve conter pelo menos 1 item(ns)" in mensagens(exc.value.errors())


def test_alteracao_parcial_traz_so_o_informado():
    alt = FuncionarioAlteracao(cargo="Supervisor")
    assert alt.model_dump(exclude_unset=True) == {"cargo": "Supervisor"}


@pytest.mark.parametrize(("valor", "esperado"), [("off", None), ("OFF", None), ("3", 3)])
def test_prepare_threshold(monkeypatch, valor, esperado):
    from mercado.config import carregar

    monkeypatch.setenv("PREPARE_THRESHOLD", valor)
    assert carregar().prepare_threshold == esperado


ENV_ARQUIVO = "PGHOST=host-do-arquivo\nPGDATABASE=db-do-arquivo\nPGUSER=user-do-arquivo\n"
VARIAVEIS = ("PGHOST", "PGDATABASE", "PGUSER")


def test_carregar_le_env_da_pasta_atual(tmp_path, monkeypatch):
    import os

    from mercado.config import carregar

    (tmp_path / ".env").write_text(ENV_ARQUIVO, encoding="utf-8")
    for v in VARIAVEIS:
        monkeypatch.setenv(v, "provisorio")
        monkeypatch.delenv(v)
    monkeypatch.chdir(tmp_path)
    carregar()
    assert os.environ["PGHOST"] == "host-do-arquivo"


def test_ambiente_tem_prioridade_sobre_arquivo(tmp_path, monkeypatch):
    import os

    from mercado.config import carregar

    (tmp_path / ".env").write_text(ENV_ARQUIVO, encoding="utf-8")
    for v in VARIAVEIS:
        monkeypatch.setenv(v, "do-ambiente")
    monkeypatch.chdir(tmp_path)
    carregar()
    assert os.environ["PGHOST"] == "do-ambiente"