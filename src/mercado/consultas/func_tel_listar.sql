SELECT numero
  FROM telefone_funcionario
 WHERE funcionario_id = %(funcionario_id)s
 ORDER BY numero
