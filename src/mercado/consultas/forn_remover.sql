DELETE FROM fornecedor
 WHERE id = %(id)s
RETURNING id
