-- Dados de exemplo do domínio MERCADO (baseados no TP2).
--
-- Ids de categorias, fornecedores, funcionários, produtos e movimentações são
-- inseridos com OVERRIDING SYSTEM VALUE para preservar os números de referência
-- do TP2, ajustando as sequências IDENTITY em seguida com setval.
--
-- Os CPFs/CNPJs iniciais do TP2 (ex.: 11111111111, 00000000000100) servem como
-- dados já cadastrados; novos cadastros conferem dígitos verificadores válidos.
--
-- Casos para junções externas (LEFT JOIN):
--   * Categoria 9 (Utilidades): sem produtos associados.
--   * Fornecedor 9 (Utilidades Domésticas Lar Doce Lar Ltda): sem entregas registradas.
--   * Produto 11 (Detergente Líquido 500ml): sem lotes cadastrados (SEM ESTOQUE).
--   * Funcionário 1 (Ana Paula Silva): sem gerente superior (gerente_id NULL).

INSERT INTO categoria (id, nome) OVERRIDING SYSTEM VALUE VALUES
  (1, 'Alimentos'),
  (2, 'Bebidas'),
  (3, 'Limpeza'),
  (4, 'Higiene Pessoal'),
  (5, 'Padaria'),
  (6, 'Hortifruti'),
  (7, 'Frios e Laticínios'),
  (8, 'Açougue'),
  (9, 'Utilidades'),
  (10, 'Bomboniere');

SELECT setval(pg_get_serial_sequence('categoria', 'id'),
              (SELECT max(id) FROM categoria));

INSERT INTO fornecedor (id, cnpj, razao_social) OVERRIDING SYSTEM VALUE VALUES
  (1, '11111111000111', 'Distribuidora Alimentos do Brasil S.A.'),
  (2, '22222222000122', 'Companhia de Bebidas do Nordeste Ltda'),
  (3, '33333333000133', 'Produtos de Limpeza LimpMax Indústria e Comércio'),
  (4, '44444444000144', 'Higiene Total Distribuidora de Cosméticos Ltda'),
  (5, '55555555000155', 'Moinho e Padaria Central Insumos S.A.'),
  (6, '66666666000166', 'Hortifruti Fazenda Verde Vida Ltda'),
  (7, '77777777000177', 'Laticínios Serra Branca Cooperativa'),
  (8, '88888888000188', 'Frigorífico Boi Gordo Carnes Selecionadas S.A.'),
  (9, '99999999000199', 'Utilidades Domésticas Lar Doce Lar Ltda'),
  (10, '00000000000100', 'Doces e Confeitaria Doce Mel Distribuidora');

SELECT setval(pg_get_serial_sequence('fornecedor', 'id'),
              (SELECT max(id) FROM fornecedor));

INSERT INTO funcionario (id, cpf, nome, cargo, escala, gerente_id) OVERRIDING SYSTEM VALUE VALUES
  (1, '11111111111', 'Ana Paula Silva', 'Gerente Geral', '5x2 (Seg a Sex)', NULL),
  (2, '22222222222', 'Bruno Carvalho Souza', 'Subgerente de Loja', '5x2 (Seg a Sex)', 1),
  (3, '33333333333', 'Carlos Eduardo Oliveira', 'Estoquista Chefe', '5x2 (Seg a Sex)', 1),
  (4, '44444444444', 'Daniela Lima Ferreira', 'Repositora de Estoque', '6x1 (com Sábados)', 1),
  (5, '55555555555', 'Eduardo Martins Santos', 'Atendente Comercial', '6x1 (com Sábados)', 1),
  (6, '66666666666', 'Fernanda Costa Ribeiro', 'Açougueira Especialista', '6x1 (com Sábados)', 1),
  (7, '77777777777', 'Gabriel Rocha Mendes', 'Padeiro Líder', '5x2 (Seg a Sex)', 1),
  (8, '88888888888', 'Helena Beatriz Martins', 'Operadora de Caixa', 'Plantão Final de Semana (Sábado/Domingo)', 1),
  (9, '99999999999', 'Igor Nascimento Alves', 'Auxiliar de Limpeza', '5x2 (Seg a Sex)', 1),
  (10, '00000000000', 'Juliana Cristina Ribeiro', 'Fiscal de Prevenção e Perdas', '6x1 (com Sábados)', 1);

SELECT setval(pg_get_serial_sequence('funcionario', 'id'),
              (SELECT max(id) FROM funcionario));

INSERT INTO telefone_fornecedor (fornecedor_id, numero) VALUES
  (1, '85988881111'),
  (1, '8532221111'),
  (2, '85988882222'),
  (3, '85988883333'),
  (4, '85988884444'),
  (5, '85988885555'),
  (6, '85988886666'),
  (7, '85988887777'),
  (8, '85988888888'),
  (9, '85988889999'),
  (10, '85988880000');

INSERT INTO telefone_funcionario (funcionario_id, numero) VALUES
  (1, '85999991111'),
  (1, '85981112233'),
  (2, '85999992222'),
  (3, '85999993333'),
  (4, '85999994444'),
  (5, '85999995555'),
  (6, '85999996666'),
  (7, '85999997777'),
  (8, '85999998888'),
  (9, '85999999999'),
  (10, '85999990000');

INSERT INTO produto (id, categoria_id, nome, estoque_minimo, preco) OVERRIDING SYSTEM VALUE VALUES
  (1, 1, 'Arroz Parboilizado 5kg', 25, 26.78),
  (2, 1, 'Feijão Carioca 1kg', 15, 9.35),
  (3, 2, 'Refrigerante Guaraná 2L', 30, 9.50),
  (4, 3, 'Sabão em Pó Concentrado 1kg', 12, 14.00),
  (5, 4, 'Shampoo Anticaspa 400ml', 10, 18.90),
  (6, 5, 'Pão Francês Tradicional kg', 10, 12.00),
  (7, 6, 'Tomate Italiano kg', 15, 7.50),
  (8, 7, 'Queijo Prato Fatiado kg', 10, 45.00),
  (9, 8, 'Carne Bovina Alcatra kg', 12, 39.90),
  (10, 10, 'Chocolate Barra Meio Amargo 90g', 25, 6.50),
  (11, 3, 'Detergente Líquido 500ml', 20, 3.50);  -- sem lotes para junção externa

SELECT setval(pg_get_serial_sequence('produto', 'id'),
              (SELECT max(id) FROM produto));

INSERT INTO lote (produto_id, num_lote, data_validade, qtd) VALUES
  (1, 101, (CURRENT_DATE + INTERVAL '300 days')::DATE, 100),
  (1, 102, (CURRENT_DATE + INTERVAL '20 days')::DATE, 15),   -- validade próxima (< 30 dias)
  (2, 103, (CURRENT_DATE + INTERVAL '180 days')::DATE, 80),
  (3, 104, (CURRENT_DATE + INTERVAL '90 days')::DATE, 120),
  (4, 105, (CURRENT_DATE + INTERVAL '400 days')::DATE, 50),
  (5, 106, (CURRENT_DATE + INTERVAL '15 days')::DATE, 8),    -- estoque abaixo do mínimo
  (6, 107, (CURRENT_DATE + INTERVAL '3 days')::DATE, 25),
  (7, 108, (CURRENT_DATE + INTERVAL '5 days')::DATE, 35),
  (8, 109, (CURRENT_DATE + INTERVAL '10 days')::DATE, 5),
  (9, 110, (CURRENT_DATE + INTERVAL '7 days')::DATE, 30),
  (10, 111, (CURRENT_DATE + INTERVAL '240 days')::DATE, 200),
  (2, 112, (CURRENT_DATE - INTERVAL '5 days')::DATE, 10),    -- lote vencido para testes de baixa/perda
  (8, 113, (CURRENT_DATE + INTERVAL '45 days')::DATE, 25),
  (3, 114, (CURRENT_DATE + INTERVAL '120 days')::DATE, 50);

INSERT INTO movimentacao
  (id, funcionario_id, produto_id, num_lote, data_hora, qtd_movimentada)
OVERRIDING SYSTEM VALUE VALUES
  -- Entradas (IDs 1 a 11)
  (1, 3, 1, 101, '2026-10-01 08:30:00', 100),
  (2, 3, 1, 102, '2026-10-02 09:15:00', 30),
  (3, 3, 2, 103, '2026-10-03 10:00:00', 80),
  (4, 3, 3, 104, '2026-10-05 11:20:00', 120),
  (5, 4, 4, 105, '2026-10-06 14:00:00', 50),
  (6, 4, 5, 106, '2026-10-07 15:30:00', 40),
  (7, 4, 6, 107, '2026-10-08 07:00:00', 50),
  (8, 4, 7, 108, '2026-10-09 06:45:00', 60),
  (9, 3, 8, 109, '2026-10-10 08:10:00', 30),
  (10, 3, 9, 110, '2026-10-11 09:50:00', 50),
  (11, 3, 10, 111, '2026-10-12 16:00:00', 200),
  -- Saídas (IDs 12 a 22)
  (12, 2, 1, 102, '2026-10-15 11:00:00', 15),
  (13, 2, 5, 106, '2026-10-16 13:45:00', 32),
  (14, 2, 6, 107, '2026-10-17 18:00:00', 25),
  (15, 2, 7, 108, '2026-10-18 19:20:00', 20),
  (16, 8, 8, 109, '2026-10-19 10:15:00', 25),
  (17, 8, 9, 110, '2026-10-20 12:30:00', 20),
  (18, 10, 2, 112, '2026-10-22 15:00:00', 10),
  (19, 10, 4, 105, '2026-10-23 16:20:00', 2),
  (20, 8, 3, 104, '2026-10-25 17:10:00', 10),
  (21, 2, 10, 111, '2026-10-26 14:00:00', 15),
  (22, 10, 7, 108, '2026-10-27 11:30:00', 5);

SELECT setval(pg_get_serial_sequence('movimentacao', 'id'),
              (SELECT max(id) FROM movimentacao));

INSERT INTO entrada (movimentacao_id, fornecedor_id, nota_fiscal) VALUES
  (1, 1, 1001),
  (2, 1, 1002),
  (3, 1, 1003),
  (4, 2, 2001),
  (5, 3, 3001),
  (6, 4, 4001),
  (7, 5, 5001),
  (8, 6, 6001),
  (9, 7, 7001),
  (10, 8, 8001),
  (11, 10, 9001);

INSERT INTO saida (movimentacao_id, motivo_baixa) VALUES
  (12, 'Venda ao consumidor'),
  (13, 'Venda ao consumidor'),
  (14, 'Venda ao consumidor'),
  (15, 'Venda ao consumidor'),
  (16, 'Venda ao consumidor'),
  (17, 'Venda ao consumidor'),
  (18, 'Produto vencido / Perda'),
  (19, 'Avaria no transporte / Quebra'),
  (20, 'Venda ao consumidor'),
  (21, 'Venda ao consumidor'),
  (22, 'Produto impróprio para consumo / Perda');
