DELETE FROM telefone_funcionario
 WHERE funcionario_id = %(funcionario_id)s
   AND numero = %(numero)s
RETURNING numero
