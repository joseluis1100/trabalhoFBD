import pytest
from fastapi.testclient import TestClient

from mercado.api import app

NOVO_FUNC = {
    "cpf": "529.982.247-25",
    "nome": "Lucas Silva",
    "cargo": "Operador de Caixa",
    "escala": "5x2 (Seg a Sex)",
    "gerente": {"cpf": "11111111111"},
}


@pytest.fixture
def cliente(banco_teste, dados):
    with TestClient(app) as c:
        yield c


def test_dados_invalidos_retorna_422(cliente):
    r = cliente.post(
        "/produtos",
        json={"nome": "", "categoria_id": 1, "estoque_minimo": -1, "preco": "-2"},
    )
    assert r.status_code == 422
    assert r.json()["erros"] == [
        "body.nome: não pode ficar vazio",
        "body.estoque_minimo: deve ser maior ou igual a 0",
        "body.preco: deve ser maior que 0",
    ]


def test_inexistente_retorna_404(cliente):
    assert cliente.get("/produtos/999").status_code == 404
    assert cliente.get("/categorias/999").status_code == 404
    assert cliente.get("/funcionarios/cpf/52998224725").status_code == 404
    assert cliente.get("/fornecedores/cnpj/11222333000181").status_code == 404


def test_cpf_e_cnpj_malformados_na_url_retornam_422(cliente):
    r1 = cliente.get("/funcionarios/cpf/123")
    r2 = cliente.get("/fornecedores/cnpj/123")
    assert r1.status_code == 422 and r1.json()["erros"] == ["cpf: CPF deve ter 11 dígitos"]
    assert r2.status_code == 422 and r2.json()["erros"] == ["cnpj: CNPJ deve ter 14 dígitos"]


def test_crud_produto_via_api(cliente):
    r = cliente.post(
        "/produtos",
        json={"nome": "Café 500g", "categoria_id": 1, "estoque_minimo": 10, "preco": "19.90"},
    )
    assert r.status_code == 201
    criado = r.json()
    assert criado["id"] == 12
    assert cliente.get("/produtos/12").json() == criado
    assert cliente.patch("/produtos/12", json={"preco": "22.00"}).json()["preco"] == "22.00"
    assert (
        cliente.post(
            "/produtos",
            json={"nome": "Café 500g", "categoria_id": 1, "estoque_minimo": 10, "preco": "19.90"},
        ).status_code
        == 409
    )
    assert cliente.delete("/produtos/12").status_code == 204
    assert cliente.get("/produtos/12").status_code == 404


def test_criar_obter_funcionario_pelos_dois_caminhos(cliente):
    r = cliente.post("/funcionarios", json=NOVO_FUNC)
    assert r.status_code == 201
    criado = r.json()
    assert (criado["id"], criado["cpf"], criado["gerente_id"]) == (11, "52998224725", 1)
    assert cliente.get("/funcionarios/11").json() == criado
    assert cliente.get("/funcionarios/cpf/529.982.247-25").json() == criado


def test_listar_produtos_com_filtro_e_paginacao(cliente):
    r = cliente.get("/produtos", params={"categoria_id": 1, "limite": 1, "pagina": 2})
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_venda_transacional_e_rollback_via_api(cliente):
    falha = cliente.post(
        "/movimentacoes/vendas",
        json={
            "funcionario": {"id": 2},
            "itens": [
                {"produto_id": 1, "num_lote": 101, "qtd": 4},
                {"produto_id": 2, "num_lote": 112, "qtd": 1},  # lote vencido -> rollback
            ],
        },
    )
    assert falha.status_code == 422
    assert cliente.get("/lotes/1/101").json()["qtd"] == 100

    ok = cliente.post(
        "/movimentacoes/vendas",
        json={
            "funcionario": {"cpf": "22222222222"},
            "itens": [{"produto_id": 1, "num_lote": 101, "qtd": 4}],
        },
    )
    assert ok.status_code == 201
    assert ok.json()["total_unidades"] == 4
    assert cliente.get("/lotes/1/101").json()["qtd"] == 96


def test_relatorios_via_api(cliente):
    assert cliente.get("/relatorios/painel-estoque").status_code == 200
    baixo = cliente.get("/relatorios/estoque-baixo")
    assert baixo.status_code == 200
    assert [b["produto_id"] for b in baixo.json()] == [11, 5]
    forn = cliente.get("/relatorios/fornecedores", params={"min_entregas": 0})
    assert len(forn.json()) == 10


def test_frontend_servido_na_raiz(cliente):
    r_html = cliente.get("/")
    r_js = cliente.get("/static/app.js")
    assert r_html.status_code == 200 and "MERCADO" in r_html.text
    assert r_js.status_code == 200 and "/relatorios/" in r_js.text


def test_esquema_ausente_retorna_503(banco_descartavel, monkeypatch):
    monkeypatch.setenv("PGDATABASE", banco_descartavel())
    with TestClient(app) as c:
        r = c.get("/categorias")
    assert r.status_code == 503
    assert "mercado banco criar" in r.json()["erros"][0]
