UPDATE lote
   SET qtd = qtd + %(delta)s
 WHERE produto_id = %(produto_id)s
   AND num_lote = %(num_lote)s
RETURNING produto_id, num_lote, data_validade, qtd
