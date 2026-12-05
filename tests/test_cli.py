import json

import pytest

from mercado.cli import main


def test_listar_categorias_e_json(banco_teste, dados, capsys):
    main(["categoria", "listar"])
    saida = capsys.readouterr().out
    assert "Alimentos" in saida and "Utilidades" in saida

    main(["--json", "relatorio", "estoque-baixo"])
    dados_json = json.loads(capsys.readouterr().out)
    assert [item["produto_id"] for item in dados_json] == [11, 5]


@pytest.mark.parametrize("ref", [["--id", "1"], ["--cpf", "111.111.111-11"]])
def test_obter_funcionario_por_id_ou_cpf(banco_teste, dados, capsys, ref):
    main(["funcionario", "obter", *ref])
    assert "Ana Paula Silva" in capsys.readouterr().out


def test_venda_transacional_pela_cli(banco_teste, dados, capsys):
    main(
        [
            "movimentacao",
            "venda",
            "--funcionario-id",
            "2",
            "--item",
            "1:101:5",
            "--item",
            "5:106:2",
        ]
    )
    assert "2 item(ns), 7 unidade(s)" in capsys.readouterr().out


def test_erro_de_dominio_sai_com_codigo_1(banco_teste, dados):
    with pytest.raises(SystemExit) as exc:
        main(
            [
                "movimentacao",
                "saida",
                "--funcionario-id",
                "2",
                "--produto",
                "2",
                "--lote",
                "112",
                "--qtd",
                "1",
                "--motivo",
                "Venda ao consumidor",
            ]
        )
    assert "venda não permitida" in str(exc.value.code)


def test_validacao_lista_erros_em_portugues(banco_teste, dados):
    with pytest.raises(SystemExit) as exc:
        main(["produto", "criar", "--nome", "", "--categoria", "1", "--preco", "-1"])
    assert "preco: deve ser maior que 0" in str(exc.value.code)


@pytest.mark.parametrize(
    "argv",
    [
        ["produto"],
        ["funcionario", "obter"],
        ["funcionario", "obter", "--id", "1", "--cpf", "11111111111"],
    ],
)
def test_uso_incorreto_sai_com_codigo_2(argv):
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 2


def test_banco_criar_existente_pede_recriar(banco_teste):
    with pytest.raises(SystemExit) as exc:
        main(["banco", "criar"])
    assert "--recriar" in str(exc.value.code)


def test_banco_povoar_com_limpar(banco_teste, capsys):
    main(["banco", "povoar", "--limpar"])
    assert "11 produtos" in capsys.readouterr().out


def test_esquema_ausente_orienta_criar(banco_descartavel, monkeypatch):
    monkeypatch.setenv("PGDATABASE", banco_descartavel())
    with pytest.raises(SystemExit) as exc:
        main(["categoria", "listar"])
    assert "mercado banco criar" in str(exc.value.code)
