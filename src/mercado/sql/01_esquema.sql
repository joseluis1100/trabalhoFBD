-- Esquema MERCADO (adaptado do Trabalho Prático 2)
-- Chaves primárias substitutas (GENERATED ALWAYS AS IDENTITY) nas entidades
-- principais; chaves naturais mantidas como UNIQUE NOT NULL. Todas as restrições
-- possuem nome explícito para tradução de erros em mensagens do domínio.
--
-- Exclusão: nenhuma chave estrangeira usa ON DELETE CASCADE. Remoções em cadeia
-- acontecem só quando a aplicação as pede explicitamente, dentro de uma
-- transação (por exemplo, os telefones de um fornecedor removido). Os demais
-- casos são recusados pelo banco (RESTRICT), para evitar perda acidental.
--
-- `mercado banco criar` executa este script e o 02_visoes.sql numa única
-- transação: o DDL do PostgreSQL é transacional, então uma falha desfaz tudo.

-- domínio fixo das escalas de trabalho (tipo enumerado)
CREATE TYPE escala_trabalho AS ENUM (
  '5x2 (Seg a Sex)',
  '6x1 (com Sábados)',
  'Plantão Final de Semana (Sábado/Domingo)'
);

CREATE TABLE categoria (
  id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nome VARCHAR(100) NOT NULL,
  CONSTRAINT uq_categoria_nome UNIQUE (nome),
  CONSTRAINT ck_categoria_nome CHECK (length(trim(nome)) > 0)
);

CREATE TABLE fornecedor (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  cnpj         CHAR(14) NOT NULL,
  razao_social VARCHAR(255) NOT NULL,
  CONSTRAINT uq_fornecedor_cnpj UNIQUE (cnpj),
  CONSTRAINT ck_fornecedor_cnpj CHECK (cnpj ~ '^[0-9]{14}$'),
  CONSTRAINT ck_fornecedor_razao CHECK (length(trim(razao_social)) > 0)
);

CREATE TABLE telefone_fornecedor (
  fornecedor_id BIGINT NOT NULL,
  numero        VARCHAR(20) NOT NULL,
  CONSTRAINT pk_tel_fornecedor PRIMARY KEY (fornecedor_id, numero),
  CONSTRAINT ck_tel_fornecedor_numero CHECK (numero ~ '^[0-9]{8,15}$'),
  CONSTRAINT fk_tel_fornecedor FOREIGN KEY (fornecedor_id)
    REFERENCES fornecedor (id) ON DELETE RESTRICT
);

CREATE TABLE funcionario (
  id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  cpf        CHAR(11) NOT NULL,
  nome       VARCHAR(255) NOT NULL,
  cargo      VARCHAR(120) NOT NULL,
  escala     escala_trabalho NOT NULL,
  gerente_id BIGINT,
  CONSTRAINT uq_func_cpf UNIQUE (cpf),
  CONSTRAINT ck_func_cpf CHECK (cpf ~ '^[0-9]{11}$'),
  CONSTRAINT ck_func_nome CHECK (length(trim(nome)) > 0),
  CONSTRAINT ck_func_cargo CHECK (length(trim(cargo)) > 0),
  CONSTRAINT ck_func_gerente CHECK (gerente_id <> id),
  CONSTRAINT fk_func_gerente FOREIGN KEY (gerente_id)
    REFERENCES funcionario (id) ON DELETE SET NULL
);

CREATE TABLE telefone_funcionario (
  funcionario_id BIGINT NOT NULL,
  numero         VARCHAR(20) NOT NULL,
  CONSTRAINT pk_tel_funcionario PRIMARY KEY (funcionario_id, numero),
  CONSTRAINT ck_tel_funcionario_numero CHECK (numero ~ '^[0-9]{8,15}$'),
  CONSTRAINT fk_tel_funcionario FOREIGN KEY (funcionario_id)
    REFERENCES funcionario (id) ON DELETE RESTRICT
);

CREATE TABLE produto (
  id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  categoria_id   BIGINT NOT NULL,
  nome           VARCHAR(255) NOT NULL,
  estoque_minimo INT NOT NULL DEFAULT 0,
  preco          NUMERIC(10, 2) NOT NULL,
  CONSTRAINT uq_produto_nome UNIQUE (nome),
  CONSTRAINT ck_produto_nome CHECK (length(trim(nome)) > 0),
  CONSTRAINT ck_produto_estoque_minimo CHECK (estoque_minimo >= 0),
  CONSTRAINT ck_produto_preco CHECK (preco > 0),
  CONSTRAINT fk_produto_categoria FOREIGN KEY (categoria_id)
    REFERENCES categoria (id) ON DELETE RESTRICT
);

-- entidade fraca: chave composta (produto_id, num_lote) identifica cada lote físico
CREATE TABLE lote (
  produto_id    BIGINT NOT NULL,
  num_lote      INT NOT NULL,
  data_validade DATE NOT NULL,
  qtd           INT NOT NULL DEFAULT 0,
  CONSTRAINT pk_lote PRIMARY KEY (produto_id, num_lote),
  CONSTRAINT ck_lote_num CHECK (num_lote > 0),
  CONSTRAINT ck_lote_qtd CHECK (qtd >= 0),
  CONSTRAINT fk_lote_produto FOREIGN KEY (produto_id)
    REFERENCES produto (id) ON DELETE RESTRICT
);

-- superclasse de movimentações de estoque
CREATE TABLE movimentacao (
  id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  funcionario_id  BIGINT NOT NULL,
  produto_id      BIGINT NOT NULL,
  num_lote        INT NOT NULL,
  data_hora       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  qtd_movimentada INT NOT NULL,
  CONSTRAINT ck_mov_qtd CHECK (qtd_movimentada > 0),
  CONSTRAINT fk_mov_funcionario FOREIGN KEY (funcionario_id)
    REFERENCES funcionario (id) ON DELETE RESTRICT,
  CONSTRAINT fk_mov_lote FOREIGN KEY (produto_id, num_lote)
    REFERENCES lote (produto_id, num_lote) ON DELETE RESTRICT
);

-- especialização: entrada de mercadoria por nota fiscal
CREATE TABLE entrada (
  movimentacao_id BIGINT PRIMARY KEY,
  fornecedor_id   BIGINT NOT NULL,
  nota_fiscal     INT NOT NULL,
  CONSTRAINT ck_entrada_nf CHECK (nota_fiscal > 0),
  CONSTRAINT uq_entrada_nf UNIQUE (fornecedor_id, nota_fiscal),
  CONSTRAINT fk_entrada_mov FOREIGN KEY (movimentacao_id)
    REFERENCES movimentacao (id) ON DELETE RESTRICT,
  CONSTRAINT fk_entrada_fornecedor FOREIGN KEY (fornecedor_id)
    REFERENCES fornecedor (id) ON DELETE RESTRICT
);

-- especialização: saída de mercadoria (venda, perda, avaria)
CREATE TABLE saida (
  movimentacao_id BIGINT PRIMARY KEY,
  motivo_baixa    VARCHAR(255) NOT NULL,
  CONSTRAINT ck_saida_motivo CHECK (length(trim(motivo_baixa)) > 0),
  CONSTRAINT fk_saida_mov FOREIGN KEY (movimentacao_id)
    REFERENCES movimentacao (id) ON DELETE RESTRICT
);

-- índices para FKs, filtros e ordenações usados pela aplicação
CREATE INDEX ix_produto_categoria ON produto (categoria_id);
CREATE INDEX ix_produto_nome ON produto (nome, id);
CREATE INDEX ix_func_gerente ON funcionario (gerente_id);
CREATE INDEX ix_lote_validade ON lote (data_validade);
CREATE INDEX ix_mov_func ON movimentacao (funcionario_id);
CREATE INDEX ix_mov_lote ON movimentacao (produto_id, num_lote);
CREATE INDEX ix_mov_data ON movimentacao (data_hora DESC);
CREATE INDEX ix_entrada_fornecedor ON entrada (fornecedor_id);