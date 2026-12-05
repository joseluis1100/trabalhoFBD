-- Consulta 6 do TP2: itens com preço acima da média do mercado e com estoque disponível
SELECT p.id AS produto_id,
       p.nome AS produto,
       c.nome AS categoria,
       p.preco,
       (SELECT ROUND(AVG(preco), 2) FROM produto) AS preco_medio_mercado,
       SUM(l.qtd)::INT AS estoque_disponivel,
       ROUND(SUM(l.qtd) * p.preco, 2) AS valor_financeiro_em_estoque
  FROM produto p
  JOIN categoria c ON p.categoria_id = c.id
  JOIN lote l ON p.id = l.produto_id
 WHERE p.preco > (SELECT AVG(preco) FROM produto)
 GROUP BY p.id, c.nome
HAVING SUM(l.qtd) >= %(min_estoque)s
 ORDER BY p.preco DESC, p.nome ASC
