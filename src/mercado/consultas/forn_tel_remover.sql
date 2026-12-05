DELETE FROM telefone_fornecedor
 WHERE fornecedor_id = %(fornecedor_id)s
   AND numero = %(numero)s
RETURNING numero
