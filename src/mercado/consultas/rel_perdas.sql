-- Consulta 7 do TP2: auditoria de perdas operacionais (baixas por vencimento ou avaria)
SELECT f.id AS funcionario_id,
       f.cpf,
       f.nome AS operador,
       f.cargo,
       COUNT(s.movimentacao_id)::INT AS total_ocorrencias_perda,
       SUM(m.qtd_movimentada)::INT AS total_unidades_descartadas
  FROM funcionario f
  JOIN movimentacao m ON f.id = m.funcionario_id
  JOIN saida s ON m.id = s.movimentacao_id
 WHERE s.motivo_baixa ILIKE '%perda%'
    OR s.motivo_baixa ILIKE '%vencid%'
    OR s.motivo_baixa ILIKE '%avaria%'
 GROUP BY f.id
 ORDER BY total_unidades_descartadas DESC, f.nome ASC
