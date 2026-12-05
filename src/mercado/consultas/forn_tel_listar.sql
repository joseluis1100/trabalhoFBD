SELECT numero
  FROM telefone_fornecedor
 WHERE fornecedor_id = %(fornecedor_id)s
 ORDER BY numero
