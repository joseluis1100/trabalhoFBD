-- Remove as visões e as tabelas do esquema MERCADO.
-- Usado por `mercado banco criar --recriar`, na mesma transação que recria o
-- esquema: se a recriação falhar, nada é removido.

DROP VIEW IF EXISTS vw_auditoria_movimentacoes, vw_painel_geral_estoque;

DROP TABLE IF EXISTS saida, entrada, movimentacao, lote, produto,
  telefone_funcionario, telefone_fornecedor, funcionario, fornecedor, categoria CASCADE;

-- o tipo enumerado só pode ser removido depois da tabela que o usa
DROP TYPE IF EXISTS escala_trabalho;