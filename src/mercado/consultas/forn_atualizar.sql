UPDATE fornecedor
   SET razao_social = %(razao_social)s
 WHERE id = %(id)s
RETURNING id, cnpj, razao_social
