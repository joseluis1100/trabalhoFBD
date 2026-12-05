"""Interface de linha de comando (argparse).

Cada subcomando converte argumentos em modelos Pydantic, chama o serviço
correspondente e devolve o resultado para exibição centralizada em exibir().

Códigos de saída: 0 sucesso, 1 erro de validação ou de domínio,
2 uso incorreto (argparse), 3 banco de dados indisponível.
"""

import argparse
import json
import logging
import os
import sys
from dataclasses import asdict, fields, is_dataclass
from datetime import date, datetime
from decimal import Decimal

import psycopg
from psycopg_pool import PoolTimeout
from pydantic import ValidationError

from mercado import banco
from mercado.config import carregar
from mercado.db import criar_pool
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
    VendaRegistrada,
)
from mercado.erros import ESQUEMA_AUSENTE, DadosInvalidos, ErroDominio
from mercado.mensagens import mensagens
from mercado.servicos import Servicos
from mercado.validacao import normalizar_decimal


# ------------------------------------------------------------------ formatação
def formatar(v) -> str:
    if v is None:
        return ""
    if isinstance(v, Decimal):
        return f"{v:,f}".replace(",", "_").replace(".", ",").replace("_", ".")
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    return str(v)


def tabela(linhas: list) -> str:
    if not linhas:
        return "(nenhum registro)"
    if isinstance(linhas[0], str):
        return "\n".join(linhas)
    nomes = [f.name for f in fields(linhas[0])]
    dados = [[formatar(getattr(x, n)) for n in nomes] for x in linhas]
    larg = [max(len(n), *(len(d[i]) for d in dados)) for i, n in enumerate(nomes)]
    fmt = "  ".join(f"{{:<{w}}}" for w in larg)
    return "\n".join(
        [fmt.format(*nomes), fmt.format(*("-" * w for w in larg))] + [fmt.format(*d) for d in dados]
    )


def exibir(res, como_json: bool) -> None:
    if res is None:
        return
    if como_json:
        if isinstance(res, list):
            obj = [asdict(x) if is_dataclass(x) else x for x in res]
        else:
            obj = asdict(res) if is_dataclass(res) else res
        print(json.dumps(obj, default=str, ensure_ascii=False, indent=2))
    elif isinstance(res, str):
        print(res)
    elif isinstance(res, VendaRegistrada):
        print(f"Venda registrada ({res.total_itens} item(ns), {res.total_unidades} unidade(s)):")
        print(tabela(res.movimentacoes))
    elif isinstance(res, list):
        print(tabela(res))
    elif is_dataclass(res):
        for f in fields(res):
            print(f"{f.name:<22} {formatar(getattr(res, f.name))}")


# ------------------------------------------------------------------ banco
def banco_criar(_, a) -> str:
    cfg = carregar()
    nome = os.environ["PGDATABASE"]
    criado = banco.criar_banco(cfg.conninfo, nome)
    banco.criar_esquema(cfg.conninfo, recriar=a.recriar)
    inicio = f"Banco {nome} criado. " if criado else ""
    return inicio + "Esquema e visões criados."


def banco_povoar(_, a) -> str:
    total = banco.povoar(carregar().conninfo, limpar=a.limpar)
    return f"Dados de exemplo carregados ({total} produtos)."


# ------------------------------------------------------------------ argumentos
def add_ref_func(
    c: argparse.ArgumentParser,
    opcao_id: str = "--id",
    opcao_cpf: str = "--cpf",
    obrigatorio: bool = True,
) -> None:
    g = c.add_mutually_exclusive_group(required=obrigatorio)
    g.add_argument(opcao_id, type=int, help="id do funcionário")
    g.add_argument(opcao_cpf, help="CPF do funcionário")


def add_ref_forn(
    c: argparse.ArgumentParser,
    opcao_id: str = "--id",
    opcao_cnpj: str = "--cnpj",
    obrigatorio: bool = True,
) -> None:
    g = c.add_mutually_exclusive_group(required=obrigatorio)
    g.add_argument(opcao_id, type=int, help="id do fornecedor")
    g.add_argument(opcao_cnpj, help="CNPJ do fornecedor")


def ref_func(a: argparse.Namespace, attr_id: str = "id", attr_cpf: str = "cpf") -> FuncionarioRef:
    return FuncionarioRef(id=getattr(a, attr_id), cpf=getattr(a, attr_cpf))


def ref_func_opcional(a, attr_id: str, attr_cpf: str) -> FuncionarioRef | None:
    if getattr(a, attr_id) is None and getattr(a, attr_cpf) is None:
        return None
    return ref_func(a, attr_id, attr_cpf)


def ref_forn(a: argparse.Namespace, attr_id: str = "id", attr_cnpj: str = "cnpj") -> FornecedorRef:
    return FornecedorRef(id=getattr(a, attr_id), cnpj=getattr(a, attr_cnpj))


def informados(a: argparse.Namespace, mapa: dict[str, str]) -> dict:
    return {campo: getattr(a, arg) for arg, campo in mapa.items() if getattr(a, arg) is not None}


def add_paginacao(c: argparse.ArgumentParser) -> None:
    c.add_argument("--limite", type=int, default=20)
    c.add_argument("--pagina", type=int, default=1)


# ------------------------------------------------------------------ handlers
def cat_remover(s: Servicos, a):
    s.categorias.remover(a.id)
    return f"Categoria {a.id} removida."


def forn_atualizar(s: Servicos, a):
    campos = informados(a, {"razao_social": "razao_social"})
    return s.fornecedores.atualizar(ref_forn(a), FornecedorAlteracao(**campos))


def forn_remover(s: Servicos, a):
    r = ref_forn(a)
    s.fornecedores.remover(r)
    return f"Fornecedor ({r.descricao()}) removido."


def func_criar(s: Servicos, a):
    novo = FuncionarioNovo(
        cpf=a.cpf,
        nome=a.nome,
        cargo=a.cargo,
        escala=a.escala,
        gerente=ref_func_opcional(a, "gerente_id", "gerente_cpf"),
        telefones=a.telefone or [],
    )
    return s.funcionarios.criar(novo)


def func_atualizar(s: Servicos, a):
    campos = informados(a, {"nome": "nome", "cargo": "cargo", "escala": "escala"})
    if a.sem_gerente:
        campos["gerente"] = None
    else:
        ger = ref_func_opcional(a, "gerente_id", "gerente_cpf")
        if ger is not None:
            campos["gerente"] = ger
    return s.funcionarios.atualizar(ref_func(a), FuncionarioAlteracao(**campos))


def func_remover(s: Servicos, a):
    r = ref_func(a)
    s.funcionarios.remover(r)
    return f"Funcionário ({r.descricao()}) removido."


def prod_criar(s: Servicos, a):
    novo = ProdutoNovo(
        nome=a.nome,
        categoria_id=a.categoria,
        estoque_minimo=a.estoque_minimo,
        preco=normalizar_decimal(a.preco),
    )
    return s.produtos.criar(novo)


def prod_listar(s: Servicos, a):
    pmax = Decimal(normalizar_decimal(a.preco_max)) if a.preco_max else None
    return s.produtos.listar(
        categoria_id=a.categoria,
        nome=a.nome,
        preco_max=pmax,
        apenas_abaixo_minimo=a.abaixo_minimo,
        limite=a.limite,
        pagina=a.pagina,
    )


def prod_atualizar(s: Servicos, a):
    if a.preco is not None:
        a.preco = normalizar_decimal(a.preco)
    campos = informados(
        a,
        {
            "nome": "nome",
            "categoria": "categoria_id",
            "estoque_minimo": "estoque_minimo",
            "preco": "preco",
        },
    )
    return s.produtos.atualizar(a.id, ProdutoAlteracao(**campos))


def prod_remover(s: Servicos, a):
    s.produtos.remover(a.id)
    return f"Produto {a.id} removido."


def mov_entrada(s: Servicos, a):
    nova = EntradaNova(
        funcionario=ref_func(a, "funcionario_id", "funcionario_cpf"),
        fornecedor=ref_forn(a, "fornecedor_id", "fornecedor_cnpj"),
        produto_id=a.produto,
        num_lote=a.lote,
        nota_fiscal=a.nf,
        qtd=a.qtd,
        data_validade=a.validade,
    )
    return s.movimentacoes.registrar_entrada(nova)


def mov_saida(s: Servicos, a):
    nova = SaidaNova(
        funcionario=ref_func(a, "funcionario_id", "funcionario_cpf"),
        produto_id=a.produto,
        num_lote=a.lote,
        qtd=a.qtd,
        motivo_baixa=a.motivo,
    )
    return s.movimentacoes.registrar_saida(nova)


def _parse_item_venda(texto: str) -> ItemVenda:
    partes = texto.split(":")
    if len(partes) != 3:
        raise DadosInvalidos(
            f"Formato de item inválido ({texto!r}); use PRODUTO:LOTE:QTD (ex.: 1:101:2)"
        )
    return ItemVenda(produto_id=partes[0], num_lote=partes[1], qtd=partes[2])


def mov_venda(s: Servicos, a):
    itens = [_parse_item_venda(t) for t in a.item]
    venda = VendaNova(
        funcionario=ref_func(a, "funcionario_id", "funcionario_cpf"),
        itens=itens,
        motivo_baixa=a.motivo,
    )
    return s.movimentacoes.registrar_venda(venda)


# ------------------------------------------------------------------ parser
def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mercado", description="Gestão de estoque do MERCADO")
    p.add_argument("--json", action="store_true", help="saída em JSON")
    rec = p.add_subparsers(dest="recurso", required=True, metavar="RECURSO")

    def acoes(nome: str, ajuda: str):
        sp = rec.add_parser(nome, help=ajuda)
        return sp.add_subparsers(dest="acao", required=True, metavar="AÇÃO")

    def cmd(grupo, nome: str, ajuda: str, func):
        c = grupo.add_parser(nome, help=ajuda)
        c.set_defaults(func=func)
        return c

    # banco
    g = acoes("banco", "criação do banco e carga de dados de exemplo")
    c = cmd(g, "criar", "cria o banco, se preciso, e o esquema (uma transação)", banco_criar)
    c.add_argument("--recriar", action="store_true", help="apaga e recria tabelas e visões")
    c.set_defaults(sem_pool=True)
    c = cmd(g, "povoar", "carrega os dados de exemplo (uma transação)", banco_povoar)
    c.add_argument("--limpar", action="store_true", help="apaga os dados existentes antes")
    c.set_defaults(sem_pool=True)

    # categoria
    g = acoes("categoria", "CRUD de categorias")
    c = cmd(
        g,
        "criar",
        "cadastra categoria",
        lambda s, a: s.categorias.criar(CategoriaNova(nome=a.nome)),
    )
    c.add_argument("--nome", required=True)
    c = cmd(g, "obter", "mostra uma categoria", lambda s, a: s.categorias.obter(a.id))
    c.add_argument("id", type=int)
    c = cmd(
        g,
        "listar",
        "lista categorias com filtro e paginação",
        lambda s, a: s.categorias.listar(nome=a.nome, limite=a.limite, pagina=a.pagina),
    )
    c.add_argument("--nome")
    add_paginacao(c)
    c = cmd(
        g,
        "atualizar",
        "altera o nome da categoria",
        lambda s, a: s.categorias.atualizar(a.id, CategoriaAlteracao(nome=a.nome)),
    )
    c.add_argument("id", type=int)
    c.add_argument("--nome", required=True)
    c = cmd(g, "remover", "exclui categoria", cat_remover)
    c.add_argument("id", type=int)

    # fornecedor
    g = acoes("fornecedor", "CRUD de fornecedores")
    c = cmd(
        g,
        "criar",
        "cadastra fornecedor",
        lambda s, a: s.fornecedores.criar(
            FornecedorNovo(cnpj=a.cnpj, razao_social=a.razao_social, telefones=a.telefone or [])
        ),
    )
    c.add_argument("--cnpj", required=True)
    c.add_argument("--razao-social", required=True)
    c.add_argument("--telefone", action="append", help="telefone de contato (repetível)")
    c = cmd(g, "obter", "mostra um fornecedor", lambda s, a: s.fornecedores.obter(ref_forn(a)))
    add_ref_forn(c)
    c = cmd(
        g,
        "listar",
        "lista fornecedores com filtros e paginação",
        lambda s, a: s.fornecedores.listar(
            razao_social=a.razao_social, cnpj=a.cnpj, limite=a.limite, pagina=a.pagina
        ),
    )
    c.add_argument("--razao-social")
    c.add_argument("--cnpj")
    add_paginacao(c)
    c = cmd(g, "atualizar", "altera campos do fornecedor", forn_atualizar)
    add_ref_forn(c)
    c.add_argument("--razao-social")
    c = cmd(g, "remover", "exclui fornecedor", forn_remover)
    add_ref_forn(c)
    c = cmd(
        g,
        "telefones",
        "lista telefones do fornecedor",
        lambda s, a: s.fornecedores.listar_telefones(ref_forn(a)),
    )
    add_ref_forn(c)
    c = cmd(
        g,
        "add-telefone",
        "adiciona telefone ao fornecedor",
        lambda s, a: s.fornecedores.adicionar_telefone(ref_forn(a), TelefoneNovo(numero=a.numero)),
    )
    add_ref_forn(c)
    c.add_argument("--numero", required=True)
    c = cmd(
        g,
        "remover-telefone",
        "remove telefone do fornecedor",
        lambda s, a: s.fornecedores.remover_telefone(ref_forn(a), TelefoneNovo(numero=a.numero)),
    )
    add_ref_forn(c)
    c.add_argument("--numero", required=True)

    # funcionario
    g = acoes("funcionario", "CRUD de funcionários")
    c = cmd(g, "criar", "cadastra funcionário", func_criar)
    for op in ("--cpf", "--nome", "--cargo", "--escala"):
        c.add_argument(op, required=True)
    add_ref_func(c, "--gerente-id", "--gerente-cpf", obrigatorio=False)
    c.add_argument("--telefone", action="append", help="telefone de contato (repetível)")
    c = cmd(g, "obter", "mostra um funcionário", lambda s, a: s.funcionarios.obter(ref_func(a)))
    add_ref_func(c)
    c = cmd(
        g,
        "listar",
        "lista funcionários com filtros e paginação",
        lambda s, a: s.funcionarios.listar(
            nome=a.nome,
            cargo=a.cargo,
            escala=a.escala,
            gerente_id=a.gerente_id,
            limite=a.limite,
            pagina=a.pagina,
        ),
    )
    c.add_argument("--nome")
    c.add_argument("--cargo")
    c.add_argument("--escala")
    c.add_argument("--gerente-id", type=int)
    add_paginacao(c)
    c = cmd(g, "atualizar", "altera campos informados", func_atualizar)
    add_ref_func(c)
    for op in ("--nome", "--cargo", "--escala"):
        c.add_argument(op)
    mg = c.add_mutually_exclusive_group()
    mg.add_argument("--gerente-id", type=int)
    mg.add_argument("--gerente-cpf")
    mg.add_argument("--sem-gerente", action="store_true", help="remove o vínculo de gerência")
    c = cmd(g, "remover", "exclui funcionário", func_remover)
    add_ref_func(c)
    c = cmd(
        g,
        "telefones",
        "lista telefones do funcionário",
        lambda s, a: s.funcionarios.listar_telefones(ref_func(a)),
    )
    add_ref_func(c)
    c = cmd(
        g,
        "add-telefone",
        "adiciona telefone ao funcionário",
        lambda s, a: s.funcionarios.adicionar_telefone(ref_func(a), TelefoneNovo(numero=a.numero)),
    )
    add_ref_func(c)
    c.add_argument("--numero", required=True)
    c = cmd(
        g,
        "remover-telefone",
        "remove telefone do funcionário",
        lambda s, a: s.funcionarios.remover_telefone(ref_func(a), TelefoneNovo(numero=a.numero)),
    )
    add_ref_func(c)
    c.add_argument("--numero", required=True)

    # produto
    g = acoes("produto", "CRUD de produtos")
    c = cmd(g, "criar", "cadastra produto", prod_criar)
    c.add_argument("--nome", required=True)
    c.add_argument("--categoria", type=int, required=True, help="id da categoria")
    c.add_argument("--preco", required=True)
    c.add_argument("--estoque-minimo", type=int, default=0)
    c = cmd(g, "obter", "mostra um produto", lambda s, a: s.produtos.obter(a.id))
    c.add_argument("id", type=int)
    c = cmd(g, "listar", "lista produtos com filtros e paginação", prod_listar)
    c.add_argument("--categoria", type=int)
    c.add_argument("--nome")
    c.add_argument("--preco-max")
    c.add_argument("--abaixo-minimo", action="store_true")
    add_paginacao(c)
    c = cmd(g, "atualizar", "altera campos informados", prod_atualizar)
    c.add_argument("id", type=int)
    c.add_argument("--nome")
    c.add_argument("--categoria", type=int)
    c.add_argument("--preco")
    c.add_argument("--estoque-minimo", type=int)
    c = cmd(g, "remover", "exclui produto", prod_remover)
    c.add_argument("id", type=int)

    # lote
    g = acoes("lote", "consulta de lotes de produtos")
    c = cmd(g, "obter", "mostra um lote", lambda s, a: s.lotes.obter(a.produto, a.lote))
    c.add_argument("--produto", type=int, required=True)
    c.add_argument("--lote", type=int, required=True)
    c = cmd(
        g,
        "listar",
        "lista lotes com filtros e paginação",
        lambda s, a: s.lotes.listar(
            produto_id=a.produto,
            apenas_com_estoque=a.com_estoque,
            vencendo_em_dias=a.vencendo_em,
            limite=a.limite,
            pagina=a.pagina,
        ),
    )
    c.add_argument("--produto", type=int)
    c.add_argument("--com-estoque", action="store_true")
    c.add_argument("--vencendo-em", type=int, help="dias até o vencimento")
    add_paginacao(c)

    # movimentacao
    g = acoes("movimentacao", "entradas, saídas e vendas transacionais")
    c = cmd(g, "entrada", "registra entrada de mercadoria (transação)", mov_entrada)
    add_ref_func(c, "--funcionario-id", "--funcionario-cpf")
    add_ref_forn(c, "--fornecedor-id", "--fornecedor-cnpj")
    c.add_argument("--produto", type=int, required=True)
    c.add_argument("--lote", type=int, required=True)
    c.add_argument("--nf", type=int, required=True, help="número da nota fiscal")
    c.add_argument("--qtd", type=int, required=True)
    c.add_argument("--validade", help="AAAA-MM-DD (obrigatória para lote novo)")
    c = cmd(g, "saida", "registra saída/baixa de estoque (transação)", mov_saida)
    add_ref_func(c, "--funcionario-id", "--funcionario-cpf")
    c.add_argument("--produto", type=int, required=True)
    c.add_argument("--lote", type=int, required=True)
    c.add_argument("--qtd", type=int, required=True)
    c.add_argument("--motivo", required=True)
    c = cmd(g, "venda", "registra venda multi-item (tudo ou nada)", mov_venda)
    add_ref_func(c, "--funcionario-id", "--funcionario-cpf")
    c.add_argument(
        "--item",
        action="append",
        required=True,
        help="item no formato PRODUTO:LOTE:QTD (repetível)",
    )
    c.add_argument("--motivo", default="Venda ao consumidor")
    c = cmd(g, "obter", "mostra uma movimentação", lambda s, a: s.movimentacoes.obter(a.id))
    c.add_argument("id", type=int)
    c = cmd(
        g,
        "listar",
        "lista movimentações com filtros e paginação",
        lambda s, a: s.movimentacoes.listar(
            tipo_operacao=a.tipo,
            produto_id=a.produto,
            funcionario_id=a.funcionario,
            limite=a.limite,
            pagina=a.pagina,
        ),
    )
    c.add_argument("--tipo", help="ENTRADA ou SAÍDA")
    c.add_argument("--produto", type=int)
    c.add_argument("--funcionario", type=int)
    add_paginacao(c)

    # relatórios
    g = acoes("relatorio", "consultas e visões de negócio do TP2")
    c = cmd(
        g,
        "painel-estoque",
        "painel geral de estoque e validades (visão)",
        lambda s, a: s.relatorios.painel_estoque(a.categoria),
    )
    c.add_argument("--categoria", type=int)
    c = cmd(
        g,
        "auditoria",
        "auditoria geral de movimentações (visão)",
        lambda s, a: s.relatorios.auditoria(tipo_operacao=a.tipo, produto_id=a.produto),
    )
    c.add_argument("--tipo")
    c.add_argument("--produto", type=int)
    c = cmd(
        g,
        "validade",
        "lotes próximos da validade",
        lambda s, a: s.relatorios.validade(dias=a.dias, incluir_vencidos=a.incluir_vencidos),
    )
    c.add_argument("--dias", type=int, default=45)
    c.add_argument("--incluir-vencidos", action="store_true")
    c = cmd(
        g,
        "rastreabilidade",
        "histórico de movimentações de um produto",
        lambda s, a: s.relatorios.rastreabilidade(a.produto),
    )
    c.add_argument("--produto", type=int, required=True)
    c = cmd(
        g,
        "estoque-baixo",
        "produtos com estoque abaixo do mínimo (LEFT JOIN + GROUP BY + HAVING)",
        lambda s, a: s.relatorios.estoque_baixo(a.categoria),
    )
    c.add_argument("--categoria", type=int)
    c = cmd(
        g,
        "fornecedores-categoria",
        "fornecedores homologados de uma categoria",
        lambda s, a: s.relatorios.fornecedores_por_categoria(a.categoria),
    )
    c.add_argument("--categoria", required=True)
    c = cmd(
        g,
        "fornecedores",
        "desempenho e volume de fornecimento (LEFT JOIN + GROUP BY + HAVING)",
        lambda s, a: s.relatorios.desempenho_fornecedores(a.min_entregas),
    )
    c.add_argument("--min-entregas", type=int, default=0)
    c = cmd(
        g,
        "acima-media",
        "produtos com preço acima da média e com estoque",
        lambda s, a: s.relatorios.acima_media(a.min_estoque),
    )
    c.add_argument("--min-estoque", type=int, default=1)
    cmd(
        g,
        "perdas",
        "auditoria de perdas por vencimento ou avaria",
        lambda s, a: s.relatorios.perdas(),
    )
    c = cmd(
        g,
        "escalas",
        "escala de funcionários e telefones de contato",
        lambda s, a: s.relatorios.escalas(a.termo),
    )
    c.add_argument("--termo", default="Sábado")
    return p


def main(argv: list[str] | None = None) -> None:
    a = construir_parser().parse_args(argv)
    logging.getLogger("psycopg.pool").setLevel(logging.CRITICAL)
    try:
        if getattr(a, "sem_pool", False):
            exibir(a.func(None, a), a.json)
        else:
            servicos = Servicos(criar_pool(min_size=1, espera=5))
            exibir(a.func(servicos, a), a.json)
    except ValidationError as e:
        sys.exit("\n".join(["Dados inválidos:"] + mensagens(e.errors())))
    except ErroDominio as e:
        sys.exit("Erro: " + str(e))
    except psycopg.errors.UndefinedTable:
        sys.exit("Erro: " + ESQUEMA_AUSENTE)
    except (PoolTimeout, psycopg.OperationalError) as e:
        print("Erro: banco de dados indisponível:", e, file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
