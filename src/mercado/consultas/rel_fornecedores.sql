-- Consulta 5 do TP2 (LEFT JOIN + GROUP BY + HAVING): desempenho por fornecedor
-- O LEFT JOIN inclui fornecedores que ainda não realizaram entregas (count = 0).
SELECT f.id,
       f.cnpj,
       f.razao_social AS fornecedor,
       COUNT(e.movimentacao_id)::INT AS total_entregas_realizadas,
       COALESCE(SUM(m.qtd_movimentada), 0)::INT AS volume_total_itens_fornecidos
  FROM fornecedor f
  LEFT JOIN entrada e ON f.id = e.fornecedor_id
  LEFT JOIN movimentacao m ON e.movimentacao_id = m.id
 GROUP BY f.id, f.cnpj, f.razao_social
HAVING COUNT(e.movimentacao_id) >= %(min_entregas)s
 ORDER BY volume_total_itens_fornecidos DESC, f.razao_social ASC
