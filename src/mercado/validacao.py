"""Funções puras de validação e normalização.

Levantam ValueError para que o Pydantic as reaproveite nos validadores e
agregue o erro aos demais campos.
"""

import re


def normalizar_cpf(cpf: str) -> str:
    # remove a máscara e confere só o formato: usado para CPFs que referenciam
    # funcionários já cadastrados (a existência é conferida pelo banco)
    d = re.sub(r"\D", "", cpf or "")
    if len(d) != 11:
        raise ValueError("CPF deve ter 11 dígitos")
    return d


def validar_cpf(cpf: str) -> str:
    # usado no cadastro de funcionário novo: confere os dígitos verificadores
    d = normalizar_cpf(cpf)
    if d == d[0] * 11:
        raise ValueError("CPF deve ter 11 dígitos válidos")
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if soma * 10 % 11 % 10 != int(d[n]):
            raise ValueError("dígito verificador do CPF inválido")
    return d


def normalizar_cnpj(cnpj: str) -> str:
    # remove a máscara e confere só o formato: usado para CNPJs que referenciam
    # fornecedores já cadastrados (a existência é conferida pelo banco)
    d = re.sub(r"\D", "", cnpj or "")
    if len(d) != 14:
        raise ValueError("CNPJ deve ter 14 dígitos")
    return d


def validar_cnpj(cnpj: str) -> str:
    # usado no cadastro de fornecedor novo: confere os dígitos verificadores
    d = normalizar_cnpj(cnpj)
    if d == d[0] * 14:
        raise ValueError("CNPJ deve ter 14 dígitos válidos")
    pesos1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
    pesos2 = (6, *pesos1)
    for n, pesos in ((12, pesos1), (13, pesos2)):
        resto = sum(int(d[i]) * pesos[i] for i in range(n)) % 11
        digito = 0 if resto < 2 else 11 - resto
        if digito != int(d[n]):
            raise ValueError("dígito verificador do CNPJ inválido")
    return d


def normalizar_telefone(numero: str) -> str:
    d = re.sub(r"\D", "", numero or "")
    if not 8 <= len(d) <= 15:
        raise ValueError("telefone deve conter entre 8 e 15 dígitos")
    return d


def normalizar_decimal(texto: str) -> str:
    # aceita 1.200,50 ou 25,50 ou 25.50 digitados na CLI
    texto = texto.strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    return texto


def escapar_like(texto: str) -> str:
    # % e _ digitados pelo usuário viram caracteres literais no LIKE/ILIKE
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
