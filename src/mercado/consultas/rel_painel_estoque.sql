-- Relatório baseado na Visão 1 do TP2: painel geral de estoque e validades
SELECT produto_id,
       produto,
       categoria_id,
       categoria,
       preco_unitario,
       estoque_minimo,
       total_lotes_cadastrados,
       estoque_total_atual,
       valor_total_em_estoque,
       validade_mais_proxima,
       status_abastecimento,
       status_validade
  FROM vw_painel_geral_estoque
 WHERE (%(categoria_id)s::BIGINT IS NULL OR categoria_id = %(categoria_id)s)
 ORDER BY produto_id
