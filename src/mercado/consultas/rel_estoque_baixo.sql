-- Consulta 3 do TP2 (LEFT JOIN + GROUP BY + HAVING): produtos com estoque abaixo do mínimo
-- O LEFT JOIN mantém produtos sem nenhum lote cadastrado; COALESCE(SUM(l.qtd), 0)
-- trata esses produtos com estoque 0, permitindo detectá-los no HAVING.
SELECT p.id AS produto_id,
       p.nome AS produto,
       c.nome AS categoria,
       p.estoque_minimo,
       COALESCE(SUM(l.qtd), 0)::INT AS estoque_total_atual,
       (p.estoque_minimo - COALESCE(SUM(l.qtd), 0))::INT AS deficit_reposicao
  FROM produto p
  JOIN categoria c ON p.categoria_id = c.id
  LEFT JOIN lote l ON p.id = l.produto_id
 WHERE (%(categoria_id)s::BIGINT IS NULL OR p.categoria_id = %(categoria_id)s)
 GROUP BY p.id, c.nome
HAVING COALESCE(SUM(l.qtd), 0) < p.estoque_minimo
 ORDER BY deficit_reposicao DESC, p.nome ASC
