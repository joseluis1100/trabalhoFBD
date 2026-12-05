DELETE FROM categoria
 WHERE id = %(id)s
RETURNING id
