-- Visões consultadas pela aplicação (herdadas e adaptadas do TP2)

-- VISÃO 1: Painel Executivo de Gestão de Estoque e Validades
CREATE OR REPLACE VIEW vw_painel_geral_estoque AS
SELECT p.id AS produto_id,
       p.nome AS produto,
       p.categoria_id,
       c.nome AS categoria,
       p.preco AS preco_unitario,
       p.estoque_minimo,
       COUNT(l.num_lote) AS total_lotes_cadastrados,
       COALESCE(SUM(l.qtd), 0)::INT AS estoque_total_atual,
       ROUND(COALESCE(SUM(l.qtd), 0) * p.preco, 2) AS valor_total_em_estoque,
       MIN(l.data_validade) AS validade_mais_proxima,
       CASE
         WHEN COALESCE(SUM(l.qtd), 0) = 0 THEN 'SEM ESTOQUE'
         WHEN COALESCE(SUM(l.qtd), 0) < p.estoque_minimo THEN 'ESTOQUE CRÍTICO (ABAIXO DO MÍNIMO)'
         WHEN COALESCE(SUM(l.qtd), 0) = p.estoque_minimo THEN 'ESTOQUE NO LIMITE'
         ELSE 'ESTOQUE REGULAR'
       END AS status_abastecimento,
       CASE
         WHEN MIN(l.data_validade) IS NULL THEN 'SEM LOTES'
         WHEN MIN(l.data_validade) < CURRENT_DATE THEN 'ATENÇÃO: LOTE VENCIDO DETECTADO'
         WHEN MIN(l.data_validade) <= (CURRENT_DATE + INTERVAL '30 days')::DATE THEN 'ALERTA: VENCIMENTO PRÓXIMO'
         ELSE 'VALIDADE OK'
       END AS status_validade
  FROM produto p
  JOIN categoria c ON p.categoria_id = c.id
  LEFT JOIN lote l ON p.id = l.produto_id
 GROUP BY p.id, c.nome;

-- VISÃO 2: Auditoria Geral de Movimentações de Estoque (Entradas e Saídas)
CREATE OR REPLACE VIEW vw_auditoria_movimentacoes AS
SELECT m.id AS id_mov,
       m.data_hora,
       CASE
         WHEN e.movimentacao_id IS NOT NULL THEN 'ENTRADA'
         WHEN s.movimentacao_id IS NOT NULL THEN 'SAÍDA'
         ELSE 'NÃO CLASSIFICADO'
       END AS tipo_operacao,
       p.id AS produto_id,
       p.nome AS produto,
       c.nome AS categoria,
       m.num_lote AS lote,
       l.data_validade AS validade_lote,
       m.qtd_movimentada,
       ROUND(m.qtd_movimentada * p.preco, 2) AS valor_financeiro_estimado,
       CASE
         WHEN e.movimentacao_id IS NOT NULL THEN 'NF: ' || e.nota_fiscal || ' | Forn: ' || forn.razao_social
         WHEN s.movimentacao_id IS NOT NULL THEN 'Motivo: ' || s.motivo_baixa
         ELSE '-'
       END AS detalhe_origem_destino,
       f.id AS funcionario_id,
       f.nome AS operador_responsavel,
       f.cargo AS cargo_operador
  FROM movimentacao m
  JOIN produto p ON m.produto_id = p.id
  JOIN categoria c ON p.categoria_id = c.id
  JOIN funcionario f ON m.funcionario_id = f.id
  JOIN lote l ON m.produto_id = l.produto_id AND m.num_lote = l.num_lote
  LEFT JOIN entrada e ON m.id = e.movimentacao_id
  LEFT JOIN fornecedor forn ON e.fornecedor_id = forn.id
  LEFT JOIN saida s ON m.id = s.movimentacao_id;
