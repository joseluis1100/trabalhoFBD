"""Exceções de domínio, independentes do driver, e tradução dos erros do banco."""

from psycopg import errors


class ErroDominio(Exception): ...


class Duplicidade(ErroDominio): ...


class ReferenciaInvalida(ErroDominio): ...


class DadosInvalidos(ErroDominio): ...


class RegraViolada(ErroDominio): ...


class NaoEncontrado(ErroDominio):
    def __init__(self, recurso: str, chave):
        super().__init__(f"{recurso} não encontrado: {chave}")
        self.recurso, self.chave = recurso, chave


# chave: nome da restrição no DDL (mercado/sql/01_esquema.sql)
MENSAGENS = {
    "uq_categoria_nome": "Já existe categoria com este nome",
    "ck_categoria_nome": "Nome da categoria não pode ficar vazio",
    "uq_fornecedor_cnpj": "Já existe fornecedor com este CNPJ",
    "ck_fornecedor_cnpj": "CNPJ deve ter 14 dígitos",
    "ck_fornecedor_razao": "Razão social não pode ficar vazia",
    "pk_tel_fornecedor": "Telefone já cadastrado para este fornecedor",
    "ck_tel_fornecedor_numero": "Telefone deve conter entre 8 e 15 dígitos",
    "fk_tel_fornecedor": "Fornecedor informado não existe",
    "uq_func_cpf": "Já existe funcionário com este CPF",
    "ck_func_cpf": "CPF deve ter 11 dígitos",
    "ck_func_nome": "Nome do funcionário não pode ficar vazio",
    "ck_func_cargo": "Cargo não pode ficar vazio",
    "ck_func_escala": "Escala não pode ficar vazia",
    "ck_func_gerente": "Funcionário não pode gerenciar a si mesmo",
    "fk_func_gerente": "Gerente informado não existe",
    "pk_tel_funcionario": "Telefone já cadastrado para este funcionário",
    "ck_tel_funcionario_numero": "Telefone deve conter entre 8 e 15 dígitos",
    "fk_tel_funcionario": "Funcionário informado não existe",
    "uq_produto_nome": "Já existe produto com este nome",
    "ck_produto_nome": "Nome do produto não pode ficar vazio",
    "ck_produto_estoque_minimo": "Estoque mínimo não pode ser negativo",
    "ck_produto_preco": "Preço do produto deve ser maior que zero",
    "fk_produto_categoria": "Categoria informada não existe",
    "pk_lote": "Já existe lote com este número para o produto",
    "ck_lote_num": "Número do lote deve ser maior que zero",
    "ck_lote_qtd": "Quantidade do lote não pode ser negativa",
    "fk_lote_produto": "Produto informado não existe",
    "ck_mov_qtd": "Quantidade movimentada deve ser maior que zero",
    "fk_mov_funcionario": "Funcionário informado não existe",
    "fk_mov_lote": "Lote informado não existe para o produto",
    "ck_entrada_nf": "Número da nota fiscal deve ser maior que zero",
    "uq_entrada_nf": "Nota fiscal já registrada para este fornecedor",
    "fk_entrada_mov": "Movimentação informada não existe",
    "fk_entrada_fornecedor": "Fornecedor informado não existe",
    "ck_saida_motivo": "Motivo da baixa não pode ficar vazio",
    "fk_saida_mov": "Movimentação informada não existe",
}


# psycopg.errors.UndefinedTable antes de `mercado banco criar`
ESQUEMA_AUSENTE = "O banco não tem o esquema da aplicação; rode: mercado banco criar"


def traduzir(e: errors.Error) -> ErroDominio:
    """Converte IntegrityError ou DataError em exceção de domínio."""
    if isinstance(e, errors.DataError):
        return DadosInvalidos("Dado inválido: " + (e.diag.message_primary or str(e)))
    nome = e.diag.constraint_name or ""
    msg = MENSAGENS.get(nome, "Operação viola uma regra do banco")
    if isinstance(e, errors.UniqueViolation):
        return Duplicidade(msg)
    if isinstance(e, errors.ForeignKeyViolation):
        return ReferenciaInvalida(msg)
    return DadosInvalidos(msg)
