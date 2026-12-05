import psycopg
import pytest

from mercado import banco
from mercado.config import carregar
from mercado.erros import RegraViolada


def contar(conninfo: str, consulta: str):
    with psycopg.connect(conninfo) as c:
        return c.execute(consulta).fetchone()[0]


def test_criar_banco_so_cria_uma_vez(banco_descartavel):
    nome = banco_descartavel()
    assert banco.criar_banco(carregar().conninfo, nome) is False


def test_criar_esquema_e_recriar(conninfo_vazio):
    banco.criar_esquema(conninfo_vazio)
    banco.povoar(conninfo_vazio)
    with pytest.raises(RegraViolada, match="--recriar"):
        banco.criar_esquema(conninfo_vazio)
    banco.criar_esquema(conninfo_vazio, recriar=True)
    assert contar(conninfo_vazio, "SELECT count(*) FROM produto") == 0


def test_falha_no_meio_desfaz_todo_o_esquema(conninfo_vazio, monkeypatch):
    original = banco.script

    def script_com_erro(nome):
        if nome == "02_visoes.sql":
            return "CREATE VIEW vw_quebrada AS SELECT * FROM tabela_inexistente;"
        return original(nome)

    monkeypatch.setattr(banco, "script", script_com_erro)
    with pytest.raises(psycopg.errors.UndefinedTable):
        banco.criar_esquema(conninfo_vazio)
    assert contar(conninfo_vazio, "SELECT to_regclass('produto')") is None


def test_povoar_exige_esquema(conninfo_vazio):
    with pytest.raises(RegraViolada, match="banco criar"):
        banco.povoar(conninfo_vazio)


def test_povoar_nao_duplica_e_limpar_substitui(conninfo_vazio):
    banco.criar_esquema(conninfo_vazio)
    assert banco.povoar(conninfo_vazio) == 11
    with pytest.raises(RegraViolada, match="--limpar"):
        banco.povoar(conninfo_vazio)
    assert banco.povoar(conninfo_vazio, limpar=True) == 11
    assert contar(conninfo_vazio, "SELECT max(id) FROM produto") == 11


def test_falha_na_carga_preserva_os_dados_anteriores(conninfo_vazio, monkeypatch):
    banco.criar_esquema(conninfo_vazio)
    banco.povoar(conninfo_vazio)
    original = banco.script

    def carga_com_erro(nome):
        if nome == "03_dados_exemplo.sql":
            return "INSERT INTO produto (nome) VALUES ('sem categoria');"
        return original(nome)

    monkeypatch.setattr(banco, "script", carga_com_erro)
    with pytest.raises(psycopg.errors.NotNullViolation):
        banco.povoar(conninfo_vazio, limpar=True)
    assert contar(conninfo_vazio, "SELECT count(*) FROM produto") == 11
