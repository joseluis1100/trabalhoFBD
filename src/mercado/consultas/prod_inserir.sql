INSERT INTO produto (categoria_id, nome, estoque_minimo, preco)
VALUES (%(categoria_id)s, %(nome)s, %(estoque_minimo)s, %(preco)s)
RETURNING id, categoria_id, nome, estoque_minimo, preco
