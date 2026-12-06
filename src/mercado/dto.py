"""Objetos de transferência de dados.

Entrada: modelos Pydantic, validados ao serem construídos (CLI e API usam os mesmos).
Saída: dataclasses preenchidas por class_row, sem revalidar o que o banco garante.

Funcionários podem ser indicados por id ou CPF (FuncionarioRef), e fornecedores
por id ou CNPJ (FornecedorRef).
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from mercado.validacao import (
    normalizar_cnpj,
    normalizar_cpf,
    normalizar_telefone,
    validar_cnpj,
    validar_cpf,
)

ENTRADA = ConfigDict(frozen=True, str_strip_whitespace=True)

Id = Annotated[int, Field(gt=0)]
Nome100 = Annotated[str, Field(min_length=1, max_length=100)]
Nome120 = Annotated[str, Field(min_length=1, max_length=120)]
Nome255 = Annotated[str, Field(min_length=1, max_length=255)]
Preco = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
# domínio fixo, espelhado no tipo ENUM escala_trabalho do banco (01_esquema.sql)
EscalaTrabalho = Literal[
    "5x2 (Seg a Sex)",
    "6x1 (com Sábados)",
    "Plantão Final de Semana (Sábado/Domingo)",
]


# ------------------------------------------------------------------ referências
class FuncionarioRef(BaseModel):
    """Identifica um funcionário já cadastrado por id ou por CPF (exatamente um)."""

    model_config = ENTRADA
    id: Id | None = None
    cpf: str | None = None

    @field_validator("cpf")
    @classmethod
    def cpf_formato(cls, v: str | None) -> str | None:
        return None if v is None else normalizar_cpf(v)

    @model_validator(mode="after")
    def um_dos_dois(self) -> "FuncionarioRef":
        if (self.id is None) == (self.cpf is None):
            raise ValueError("informe o id ou o CPF do funcionário (um dos dois)")
        return self

    def descricao(self) -> str:
        return f"id {self.id}" if self.id is not None else f"CPF {self.cpf}"


class FornecedorRef(BaseModel):
    """Identifica um fornecedor já cadastrado por id ou por CNPJ (exatamente um)."""

    model_config = ENTRADA
    id: Id | None = None
    cnpj: str | None = None

    @field_validator("cnpj")
    @classmethod
    def cnpj_formato(cls, v: str | None) -> str | None:
        return None if v is None else normalizar_cnpj(v)

    @model_validator(mode="after")
    def um_dos_dois(self) -> "FornecedorRef":
        if (self.id is None) == (self.cnpj is None):
            raise ValueError("informe o id ou o CNPJ do fornecedor (um dos dois)")
        return self

    def descricao(self) -> str:
        return f"id {self.id}" if self.id is not None else f"CNPJ {self.cnpj}"


# ------------------------------------------------------------------ entrada CRUD
class CategoriaNova(BaseModel):
    model_config = ENTRADA
    nome: Nome100


class CategoriaAlteracao(BaseModel):
    model_config = ENTRADA
    nome: Nome100


class TelefoneNovo(BaseModel):
    model_config = ENTRADA
    numero: str

    @field_validator("numero")
    @classmethod
    def validar_num(cls, v: str) -> str:
        return normalizar_telefone(v)


class FornecedorNovo(BaseModel):
    model_config = ENTRADA
    cnpj: str
    razao_social: Nome255
    telefones: list[str] = Field(default_factory=list)

    @field_validator("cnpj")
    @classmethod
    def cnpj_valido(cls, v: str) -> str:
        return validar_cnpj(v)

    @field_validator("telefones")
    @classmethod
    def telefones_validos(cls, vs: list[str]) -> list[str]:
        return [normalizar_telefone(v) for v in vs]


class FornecedorAlteracao(BaseModel):
    model_config = ENTRADA
    razao_social: Nome255 | None = None


class FuncionarioNovo(BaseModel):
    model_config = ENTRADA
    cpf: str
    nome: Nome255
    cargo: Nome120
    escala: EscalaTrabalho
    gerente: FuncionarioRef | None = None
    telefones: list[str] = Field(default_factory=list)

    @field_validator("cpf")
    @classmethod
    def cpf_valido(cls, v: str) -> str:
        return validar_cpf(v)

    @field_validator("telefones")
    @classmethod
    def telefones_validos(cls, vs: list[str]) -> list[str]:
        return [normalizar_telefone(v) for v in vs]


class FuncionarioAlteracao(BaseModel):
    """Atualização parcial: model_fields_set indica os campos enviados.

    gerente=None informado explicitamente remove o gerente.
    """

    model_config = ENTRADA
    nome: Nome255 | None = None
    cargo: Nome120 | None = None
    escala: EscalaTrabalho | None = None
    gerente: FuncionarioRef | None = None


class ProdutoNovo(BaseModel):
    model_config = ENTRADA
    nome: Nome255
    categoria_id: Id
    estoque_minimo: Annotated[int, Field(ge=0)] = 0
    preco: Preco


class ProdutoAlteracao(BaseModel):
    model_config = ENTRADA
    nome: Nome255 | None = None
    categoria_id: Id | None = None
    estoque_minimo: Annotated[int, Field(ge=0)] | None = None
    preco: Preco | None = None


# ------------------------------------------------------------------ entrada movimentações
class EntradaNova(BaseModel):
    model_config = ENTRADA
    funcionario: FuncionarioRef
    fornecedor: FornecedorRef
    produto_id: Id
    num_lote: Id
    nota_fiscal: Id
    qtd: Id
    data_validade: date | None = None


class SaidaNova(BaseModel):
    model_config = ENTRADA
    funcionario: FuncionarioRef
    produto_id: Id
    num_lote: Id
    qtd: Id
    motivo_baixa: Nome255


class ItemVenda(BaseModel):
    model_config = ENTRADA
    produto_id: Id
    num_lote: Id
    qtd: Id


class VendaNova(BaseModel):
    model_config = ENTRADA
    funcionario: FuncionarioRef
    itens: Annotated[list[ItemVenda], Field(min_length=1)]
    motivo_baixa: Nome255 = "Venda ao consumidor"


# ------------------------------------------------------------------ saída CRUD
@dataclass(frozen=True, slots=True)
class Categoria:
    id: int
    nome: str


@dataclass(frozen=True, slots=True)
class Fornecedor:
    id: int
    cnpj: str
    razao_social: str


@dataclass(frozen=True, slots=True)
class Funcionario:
    id: int
    cpf: str
    nome: str
    cargo: str
    escala: str
    gerente_id: int | None


@dataclass(frozen=True, slots=True)
class Produto:
    id: int
    categoria_id: int
    nome: str
    estoque_minimo: int
    preco: Decimal


@dataclass(frozen=True, slots=True)
class ProdutoResumo:
    id: int
    nome: str
    categoria_id: int
    categoria: str
    preco: Decimal
    estoque_minimo: int
    estoque_atual: int


@dataclass(frozen=True, slots=True)
class Lote:
    produto_id: int
    num_lote: int
    data_validade: date
    qtd: int


@dataclass(frozen=True, slots=True)
class LoteDetalhe:
    produto_id: int
    produto: str
    categoria: str
    num_lote: int
    data_validade: date
    qtd: int


@dataclass(frozen=True, slots=True)
class MovimentacaoRegistrada:
    id: int
    tipo_operacao: str
    funcionario_id: int
    produto_id: int
    num_lote: int
    data_hora: datetime
    qtd_movimentada: int
    estoque_lote_atual: int


@dataclass(frozen=True, slots=True)
class VendaRegistrada:
    movimentacoes: list[MovimentacaoRegistrada]
    total_itens: int
    total_unidades: int


# ------------------------------------------------------------------ saída relatórios
@dataclass(frozen=True, slots=True)
class PainelEstoque:
    produto_id: int
    produto: str
    categoria_id: int
    categoria: str
    preco_unitario: Decimal
    estoque_minimo: int
    total_lotes_cadastrados: int
    estoque_total_atual: int
    valor_total_em_estoque: Decimal
    validade_mais_proxima: date | None
    status_abastecimento: str
    status_validade: str


@dataclass(frozen=True, slots=True)
class AuditoriaMovimentacao:
    id_mov: int
    data_hora: datetime
    tipo_operacao: str
    produto_id: int
    produto: str
    categoria: str
    lote: int
    validade_lote: date
    qtd_movimentada: int
    valor_financeiro_estimado: Decimal
    detalhe_origem_destino: str
    funcionario_id: int
    operador_responsavel: str
    cargo_operador: str


@dataclass(frozen=True, slots=True)
class LoteValidade:
    produto_id: int
    produto: str
    categoria: str
    num_lote: int
    quantidade_disponivel: int
    data_validade: date
    dias_para_vencer: int


@dataclass(frozen=True, slots=True)
class RastreabilidadeProduto:
    id_mov: int
    data_hora: datetime
    produto: str
    num_lote: int
    qtd_movimentada: int
    tipo_e_origem_destino: str
    operador_responsavel: str


@dataclass(frozen=True, slots=True)
class EstoqueBaixo:
    produto_id: int
    produto: str
    categoria: str
    estoque_minimo: int
    estoque_total_atual: int
    deficit_reposicao: int


@dataclass(frozen=True, slots=True)
class FornecedorCategoria:
    id: int
    cnpj: str
    razao_social: str
    telefone: str | None


@dataclass(frozen=True, slots=True)
class DesempenhoFornecedor:
    id: int
    cnpj: str
    fornecedor: str
    total_entregas_realizadas: int
    volume_total_itens_fornecidos: int


@dataclass(frozen=True, slots=True)
class ProdutoAcimaMedia:
    produto_id: int
    produto: str
    categoria: str
    preco: Decimal
    preco_medio_mercado: Decimal
    estoque_disponivel: int
    valor_financeiro_em_estoque: Decimal


@dataclass(frozen=True, slots=True)
class PerdaOperacional:
    funcionario_id: int
    cpf: str
    operador: str
    cargo: str
    total_ocorrencias_perda: int
    total_unidades_descartadas: int


@dataclass(frozen=True, slots=True)
class EscalaFuncionario:
    funcionario_id: int
    cpf: str
    funcionario: str
    cargo: str
    escala: str
    supervisor_direto: str | None
    telefone_contato: str
