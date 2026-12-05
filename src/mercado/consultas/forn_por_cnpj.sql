SELECT id, cnpj, razao_social
  FROM fornecedor
 WHERE cnpj = %(cnpj)s
