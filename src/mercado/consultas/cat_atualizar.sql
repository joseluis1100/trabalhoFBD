UPDATE categoria
   SET nome = %(nome)s
 WHERE id = %(id)s
RETURNING id, nome
