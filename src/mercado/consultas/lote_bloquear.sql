SELECT produto_id, num_lote, data_validade, qtd
  FROM lote
 WHERE produto_id = %(produto_id)s
   AND num_lote = %(num_lote)s
   FOR UPDATE
