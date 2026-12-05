SELECT id, categoria_id, nome, estoque_minimo, preco
  FROM produto
 WHERE id = %(id)s
