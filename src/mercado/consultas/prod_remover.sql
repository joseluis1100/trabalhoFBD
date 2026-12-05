DELETE FROM produto
 WHERE id = %(id)s
RETURNING id
