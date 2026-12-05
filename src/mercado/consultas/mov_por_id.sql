SELECT id_mov, data_hora, tipo_operacao, produto_id, produto, categoria,
       lote, validade_lote, qtd_movimentada, valor_financeiro_estimado,
       detalhe_origem_destino, funcionario_id, operador_responsavel, cargo_operador
  FROM vw_auditoria_movimentacoes
 WHERE id_mov = %(id)s
