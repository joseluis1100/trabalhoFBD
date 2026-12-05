INSERT INTO lote (produto_id, num_lote, data_validade, qtd)
VALUES (%(produto_id)s, %(num_lote)s, %(data_validade)s, %(qtd)s)
RETURNING produto_id, num_lote, data_validade, qtd
