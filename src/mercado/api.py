"""Interface web (FastAPI) sobre os mesmos serviços da CLI.

Execução em desenvolvimento:

    uv run fastapi dev src/mercado/api.py

As rotas são `def` síncronas: o FastAPI as executa em threads e o Psycopg
síncrono funciona sem mudança. Documentação interativa em /docs.
"""

from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from mercado.db import criar_pool
from mercado.dto import (
    AuditoriaMovimentacao,
    Categoria,
    CategoriaAlteracao,
    CategoriaNova,
    DesempenhoFornecedor,
    EntradaNova,
    EscalaFuncionario,
    EstoqueBaixo,
    Fornecedor,
    FornecedorAlteracao,
    FornecedorCategoria,
    FornecedorNovo,
    FornecedorRef,
    Funcionario,
    FuncionarioAlteracao,
    FuncionarioNovo,
    FuncionarioRef,
    Lote,
    LoteDetalhe,
    LoteValidade,
    MovimentacaoRegistrada,
    PainelEstoque,
    PerdaOperacional,
    Produto,
    ProdutoAcimaMedia,
    ProdutoAlteracao,
    ProdutoNovo,
    ProdutoResumo,
    RastreabilidadeProduto,
    SaidaNova,
    TelefoneNovo,
    VendaNova,
    VendaRegistrada,
)
from mercado.erros import (
    ESQUEMA_AUSENTE,
    DadosInvalidos,
    Duplicidade,
    ErroDominio,
    NaoEncontrado,
    ReferenciaInvalida,
    RegraViolada,
)
from mercado.mensagens import mensagens
from mercado.servicos import Servicos


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = criar_pool()
    app.state.servicos = Servicos(pool)
    yield
    pool.close()


app = FastAPI(title="MERCADO - Controle de Estoque", lifespan=lifespan)

WEB_DIR = Path(__file__).resolve().parent / "web"
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


def servicos(request: Request) -> Servicos:
    return request.app.state.servicos


S = Annotated[Servicos, Depends(servicos)]


def func_por_id(id: int) -> FuncionarioRef:
    return FuncionarioRef(id=id)


def func_por_cpf(cpf: str) -> FuncionarioRef:
    return FuncionarioRef(cpf=cpf)


def forn_por_id(id: int) -> FornecedorRef:
    return FornecedorRef(id=id)


def forn_por_cnpj(cnpj: str) -> FornecedorRef:
    return FornecedorRef(cnpj=cnpj)


# ------------------------------------------------------------------ erros
STATUS = {
    NaoEncontrado: 404,
    Duplicidade: 409,
    ReferenciaInvalida: 409,
    DadosInvalidos: 422,
    RegraViolada: 422,
}


@app.exception_handler(ErroDominio)
def erro_dominio(request: Request, e: ErroDominio):
    status = STATUS.get(type(e), 400)
    return JSONResponse({"erros": [str(e)]}, status_code=status)


@app.exception_handler(psycopg.errors.UndefinedTable)
def esquema_ausente(request: Request, e: psycopg.errors.UndefinedTable):
    return JSONResponse({"erros": [ESQUEMA_AUSENTE]}, status_code=503)


@app.exception_handler(RequestValidationError)
def erro_validacao(request: Request, e: RequestValidationError):
    return JSONResponse({"erros": mensagens(e.errors())}, status_code=422)


@app.exception_handler(ValidationError)
def erro_modelo(request: Request, e: ValidationError):
    return JSONResponse({"erros": mensagens(e.errors())}, status_code=422)


# ------------------------------------------------------------------ categorias
@app.post("/categorias", status_code=201)
def criar_categoria(nova: CategoriaNova, s: S) -> Categoria:
    return s.categorias.criar(nova)


@app.get("/categorias")
def listar_categorias(
    s: S,
    nome: str | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> list[Categoria]:
    return s.categorias.listar(nome=nome, limite=limite, pagina=pagina)


@app.get("/categorias/{id}")
def obter_categoria(id: int, s: S) -> Categoria:
    return s.categorias.obter(id)


@app.patch("/categorias/{id}")
def atualizar_categoria(id: int, alteracao: CategoriaAlteracao, s: S) -> Categoria:
    return s.categorias.atualizar(id, alteracao)


@app.delete("/categorias/{id}", status_code=204)
def remover_categoria(id: int, s: S) -> None:
    s.categorias.remover(id)


# ------------------------------------------------------------------ fornecedores
@app.post("/fornecedores", status_code=201)
def criar_fornecedor(novo: FornecedorNovo, s: S) -> Fornecedor:
    return s.fornecedores.criar(novo)


@app.get("/fornecedores")
def listar_fornecedores(
    s: S,
    razao_social: str | None = None,
    cnpj: str | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> list[Fornecedor]:
    return s.fornecedores.listar(razao_social=razao_social, cnpj=cnpj, limite=limite, pagina=pagina)


@app.get("/fornecedores/{id}")
def obter_fornecedor(id: int, s: S) -> Fornecedor:
    return s.fornecedores.obter(forn_por_id(id))


@app.get("/fornecedores/cnpj/{cnpj}")
def obter_fornecedor_por_cnpj(cnpj: str, s: S) -> Fornecedor:
    return s.fornecedores.obter(forn_por_cnpj(cnpj))


@app.patch("/fornecedores/{id}")
def atualizar_fornecedor(id: int, alteracao: FornecedorAlteracao, s: S) -> Fornecedor:
    return s.fornecedores.atualizar(forn_por_id(id), alteracao)


@app.patch("/fornecedores/cnpj/{cnpj}")
def atualizar_fornecedor_por_cnpj(cnpj: str, alteracao: FornecedorAlteracao, s: S) -> Fornecedor:
    return s.fornecedores.atualizar(forn_por_cnpj(cnpj), alteracao)


@app.delete("/fornecedores/{id}", status_code=204)
def remover_fornecedor(id: int, s: S) -> None:
    s.fornecedores.remover(forn_por_id(id))


@app.delete("/fornecedores/cnpj/{cnpj}", status_code=204)
def remover_fornecedor_por_cnpj(cnpj: str, s: S) -> None:
    s.fornecedores.remover(forn_por_cnpj(cnpj))


@app.get("/fornecedores/{id}/telefones")
def listar_telefones_fornecedor(id: int, s: S) -> list[str]:
    return s.fornecedores.listar_telefones(forn_por_id(id))


@app.post("/fornecedores/{id}/telefones", status_code=201)
def adicionar_telefone_fornecedor(id: int, tel: TelefoneNovo, s: S) -> list[str]:
    return s.fornecedores.adicionar_telefone(forn_por_id(id), tel)


@app.delete("/fornecedores/{id}/telefones/{numero}")
def remover_telefone_fornecedor(id: int, numero: str, s: S) -> list[str]:
    return s.fornecedores.remover_telefone(forn_por_id(id), TelefoneNovo(numero=numero))


# ------------------------------------------------------------------ funcionários
@app.post("/funcionarios", status_code=201)
def criar_funcionario(novo: FuncionarioNovo, s: S) -> Funcionario:
    return s.funcionarios.criar(novo)


@app.get("/funcionarios")
def listar_funcionarios(
    s: S,
    nome: str | None = None,
    cargo: str | None = None,
    escala: str | None = None,
    gerente_id: int | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> list[Funcionario]:
    return s.funcionarios.listar(
        nome=nome,
        cargo=cargo,
        escala=escala,
        gerente_id=gerente_id,
        limite=limite,
        pagina=pagina,
    )


@app.get("/funcionarios/{id}")
def obter_funcionario(id: int, s: S) -> Funcionario:
    return s.funcionarios.obter(func_por_id(id))


@app.get("/funcionarios/cpf/{cpf}")
def obter_funcionario_por_cpf(cpf: str, s: S) -> Funcionario:
    return s.funcionarios.obter(func_por_cpf(cpf))


@app.patch("/funcionarios/{id}")
def atualizar_funcionario(id: int, alteracao: FuncionarioAlteracao, s: S) -> Funcionario:
    return s.funcionarios.atualizar(func_por_id(id), alteracao)


@app.patch("/funcionarios/cpf/{cpf}")
def atualizar_funcionario_por_cpf(cpf: str, alteracao: FuncionarioAlteracao, s: S) -> Funcionario:
    return s.funcionarios.atualizar(func_por_cpf(cpf), alteracao)


@app.delete("/funcionarios/{id}", status_code=204)
def remover_funcionario(id: int, s: S) -> None:
    s.funcionarios.remover(func_por_id(id))


@app.delete("/funcionarios/cpf/{cpf}", status_code=204)
def remover_funcionario_por_cpf(cpf: str, s: S) -> None:
    s.funcionarios.remover(func_por_cpf(cpf))


@app.get("/funcionarios/{id}/telefones")
def listar_telefones_funcionario(id: int, s: S) -> list[str]:
    return s.funcionarios.listar_telefones(func_por_id(id))


@app.post("/funcionarios/{id}/telefones", status_code=201)
def adicionar_telefone_funcionario(id: int, tel: TelefoneNovo, s: S) -> list[str]:
    return s.funcionarios.adicionar_telefone(func_por_id(id), tel)


@app.delete("/funcionarios/{id}/telefones/{numero}")
def remover_telefone_funcionario(id: int, numero: str, s: S) -> list[str]:
    return s.funcionarios.remover_telefone(func_por_id(id), TelefoneNovo(numero=numero))


# ------------------------------------------------------------------ produtos
@app.post("/produtos", status_code=201)
def criar_produto(novo: ProdutoNovo, s: S) -> Produto:
    return s.produtos.criar(novo)


@app.get("/produtos")
def listar_produtos(
    s: S,
    categoria_id: int | None = None,
    nome: str | None = None,
    preco_max: Decimal | None = None,
    abaixo_minimo: bool = False,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> list[ProdutoResumo]:
    return s.produtos.listar(
        categoria_id=categoria_id,
        nome=nome,
        preco_max=preco_max,
        apenas_abaixo_minimo=abaixo_minimo,
        limite=limite,
        pagina=pagina,
    )


@app.get("/produtos/{id}")
def obter_produto(id: int, s: S) -> Produto:
    return s.produtos.obter(id)


@app.patch("/produtos/{id}")
def atualizar_produto(id: int, alteracao: ProdutoAlteracao, s: S) -> Produto:
    return s.produtos.atualizar(id, alteracao)


@app.delete("/produtos/{id}", status_code=204)
def remover_produto(id: int, s: S) -> None:
    s.produtos.remover(id)


# ------------------------------------------------------------------ lotes
@app.get("/lotes")
def listar_lotes(
    s: S,
    produto_id: int | None = None,
    com_estoque: bool = False,
    vencendo_em: Annotated[int | None, Query(ge=0)] = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> list[LoteDetalhe]:
    return s.lotes.listar(
        produto_id=produto_id,
        apenas_com_estoque=com_estoque,
        vencendo_em_dias=vencendo_em,
        limite=limite,
        pagina=pagina,
    )


@app.get("/lotes/{produto_id}/{num_lote}")
def obter_lote(produto_id: int, num_lote: int, s: S) -> Lote:
    return s.lotes.obter(produto_id, num_lote)


# ------------------------------------------------------------------ movimentações
@app.post("/movimentacoes/entradas", status_code=201)
def registrar_entrada(nova: EntradaNova, s: S) -> MovimentacaoRegistrada:
    return s.movimentacoes.registrar_entrada(nova)


@app.post("/movimentacoes/saidas", status_code=201)
def registrar_saida(nova: SaidaNova, s: S) -> MovimentacaoRegistrada:
    return s.movimentacoes.registrar_saida(nova)


@app.post("/movimentacoes/vendas", status_code=201)
def registrar_venda(venda: VendaNova, s: S) -> VendaRegistrada:
    return s.movimentacoes.registrar_venda(venda)


@app.get("/movimentacoes")
def listar_movimentacoes(
    s: S,
    tipo: str | None = None,
    produto_id: int | None = None,
    funcionario_id: int | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    pagina: Annotated[int, Query(ge=1)] = 1,
) -> list[AuditoriaMovimentacao]:
    return s.movimentacoes.listar(
        tipo_operacao=tipo,
        produto_id=produto_id,
        funcionario_id=funcionario_id,
        limite=limite,
        pagina=pagina,
    )


@app.get("/movimentacoes/{id}")
def obter_movimentacao(id: int, s: S) -> AuditoriaMovimentacao:
    return s.movimentacoes.obter(id)


# ------------------------------------------------------------------ relatórios
@app.get("/relatorios/painel-estoque")
def relatorio_painel_estoque(s: S, categoria_id: int | None = None) -> list[PainelEstoque]:
    return s.relatorios.painel_estoque(categoria_id)


@app.get("/relatorios/auditoria")
def relatorio_auditoria(
    s: S, tipo: str | None = None, produto_id: int | None = None
) -> list[AuditoriaMovimentacao]:
    return s.relatorios.auditoria(tipo_operacao=tipo, produto_id=produto_id)


@app.get("/relatorios/validade")
def relatorio_validade(
    s: S,
    dias: Annotated[int, Query(ge=0)] = 45,
    incluir_vencidos: bool = False,
) -> list[LoteValidade]:
    return s.relatorios.validade(dias=dias, incluir_vencidos=incluir_vencidos)


@app.get("/relatorios/rastreabilidade/{produto_id}")
def relatorio_rastreabilidade(produto_id: int, s: S) -> list[RastreabilidadeProduto]:
    return s.relatorios.rastreabilidade(produto_id)


@app.get("/relatorios/estoque-baixo")
def relatorio_estoque_baixo(s: S, categoria_id: int | None = None) -> list[EstoqueBaixo]:
    return s.relatorios.estoque_baixo(categoria_id)


@app.get("/relatorios/fornecedores-categoria")
def relatorio_fornecedores_categoria(
    s: S, categoria: Annotated[str, Query(min_length=1)]
) -> list[FornecedorCategoria]:
    return s.relatorios.fornecedores_por_categoria(categoria)


@app.get("/relatorios/fornecedores")
def relatorio_fornecedores(
    s: S, min_entregas: Annotated[int, Query(ge=0)] = 0
) -> list[DesempenhoFornecedor]:
    return s.relatorios.desempenho_fornecedores(min_entregas)


@app.get("/relatorios/acima-media")
def relatorio_acima_media(
    s: S, min_estoque: Annotated[int, Query(ge=1)] = 1
) -> list[ProdutoAcimaMedia]:
    return s.relatorios.acima_media(min_estoque)


@app.get("/relatorios/perdas")
def relatorio_perdas(s: S) -> list[PerdaOperacional]:
    return s.relatorios.perdas()


@app.get("/relatorios/escalas")
def relatorio_escalas(
    s: S, termo: Annotated[str, Query(min_length=1)] = "Sábado"
) -> list[EscalaFuncionario]:
    return s.relatorios.escalas(termo)
