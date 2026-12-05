INSERT INTO fornecedor (cnpj, razao_social)
VALUES (%(cnpj)s, %(razao_social)s)
RETURNING id, cnpj, razao_social
