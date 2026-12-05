-- Consulta 2 do TP2: rastreabilidade de movimentações por produto
SELECT m.id AS id_mov,
       m.data_hora,
       p.nome AS produto,
       l.num_lote,
       m.qtd_movimentada,
       CASE
         WHEN e.movimentacao_id IS NOT NULL THEN 'Entrada - Fornecedor: ' || forn.razao_social || ' (NF: ' || e.nota_fiscal || ')'
         WHEN s.movimentacao_id IS NOT NULL THEN 'Saída - Motivo: ' || s.motivo_baixa
         ELSE 'Indefinido'
       END AS tipo_e_origem_destino,
       f.nome AS operador_responsavel
  FROM movimentacao m
  JOIN produto p ON m.produto_id = p.id
  JOIN lote l ON m.produto_id = l.produto_id AND m.num_lote = l.num_lote
  JOIN funcionario f ON m.funcionario_id = f.id
  LEFT JOIN entrada e ON m.id = e.movimentacao_id
  LEFT JOIN fornecedor forn ON e.fornecedor_id = forn.id
  LEFT JOIN saida s ON m.id = s.movimentacao_id
 WHERE p.id = %(produto_id)s
 ORDER BY m.data_hora DESC, m.id DESC
