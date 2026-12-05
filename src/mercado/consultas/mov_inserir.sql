INSERT INTO movimentacao (funcionario_id, produto_id, num_lote, qtd_movimentada)
VALUES (%(funcionario_id)s, %(produto_id)s, %(num_lote)s, %(qtd_movimentada)s)
RETURNING id, data_hora
