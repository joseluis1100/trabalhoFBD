-- Consulta 1 do TP2: produtos e lotes próximos da data de validade
SELECT p.id AS produto_id,
       p.nome AS produto,
       c.nome AS categoria,
       l.num_lote,
       l.qtd AS quantidade_disponivel,
       l.data_validade,
       (l.data_validade - CURRENT_DATE)::INT AS dias_para_vencer
  FROM produto p
  JOIN categoria c ON p.categoria_id = c.id
  JOIN lote l ON p.id = l.produto_id
 WHERE (%(incluir_vencidos)s OR l.data_validade >= CURRENT_DATE)
   AND l.data_validade <= (CURRENT_DATE + %(dias)s * INTERVAL '1 day')::DATE
 ORDER BY l.data_validade ASC, p.id ASC, l.num_lote ASC
