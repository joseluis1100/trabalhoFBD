-- Apaga todos os dados e reinicia as sequências IDENTITY.
-- Usado por `mercado banco povoar --limpar`, na mesma transação que carrega os
-- dados de exemplo: se a carga falhar, os dados anteriores continuam lá.

TRUNCATE saida, entrada, movimentacao, lote, produto,
  telefone_funcionario, telefone_fornecedor, funcionario, fornecedor, categoria
  RESTART IDENTITY CASCADE;
