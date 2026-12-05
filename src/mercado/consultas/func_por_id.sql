SELECT id, cpf, nome, cargo, escala, gerente_id
  FROM funcionario
 WHERE id = %(id)s
