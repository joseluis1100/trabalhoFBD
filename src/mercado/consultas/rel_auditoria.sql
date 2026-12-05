-- Relatório baseado na Visão 2 do TP2: auditoria geral de movimentações
SELECT id_mov,
       data_hora,
       tipo_operacao,
       produto_id,
       produto,
       categoria,
       lote,
       validade_lote,
       qtd_movimentada,
       valor_financeiro_estimado,
       detalhe_origem_destino,
       funcionario_id,
       operador_responsavel,
       cargo_operador
  FROM vw_auditoria_movimentacoes
 WHERE (%(tipo_operacao)s::TEXT IS NULL OR tipo_operacao = %(tipo_operacao)s)
   AND (%(produto_id)s::BIGINT IS NULL OR produto_id = %(produto_id)s)
 ORDER BY id_mov DESC
