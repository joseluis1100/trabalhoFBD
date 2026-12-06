# MERCADO — Sistema de Gestão de Estoque

Aplicação em Python para controle de estoque de mercado, com PostgreSQL, interface de linha de comando (CLI) e API REST. O projeto implementa os requisitos de banco, consultas, visões, transações e testes do Trabalho Prático 2 em uma aplicação executável no Trabalho Prático 3.

## Funcionalidades

- CRUD de categorias, fornecedores, funcionários e produtos.
- Cadastro e consulta de telefones e lotes.
- Entradas, saídas e vendas com transações de banco.
- Relatórios derivados das consultas e visões do TP2.
- Validação com Pydantic e mensagens de erro.
- CLI com saída textual ou JSON.
- API REST com documentação interativa em `/docs`.
- Testes automatizados contra PostgreSQL real.

## Arquitetura

O projeto usa uma arquitetura em camadas:

- `src/mercado/dto.py`: modelos de entrada Pydantic e objetos de saída.
- `src/mercado/validacao.py`: normalização e validação de CPF, CNPJ, telefone e campos.
- `src/mercado/repositorios/`: acesso SQL ao PostgreSQL.
- `src/mercado/servicos/`: regras de negócio e chamadas transacionais aos repositórios.
- `src/mercado/cli.py`: interface argparse que usa os mesmos serviços da API.
- `src/mercado/api.py`: API FastAPI, com tratamento de erros e documentação.
- `src/mercado/sql/`: esquema, visões e dados de exemplo.
- `src/mercado/consultas/`: SQL das consultas usadas pelos relatórios.
- `tests/`: testes de banco, repositórios, serviços, CLI, API e validação.

A conexão usa `psycopg3`, pool de conexões e variáveis padrão da libpq (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`).

## Pré-requisitos

- Python 3.12.
- [uv](https://docs.astral.sh/uv/) para instalar dependências e executar comandos.
- PostgreSQL 17 local ou Docker com Docker Compose.

## Instalação local

No diretório do projeto:

```bash
uv sync
cp .env.example .env
```

Edite `.env` e configure a conexão. Exemplo para PostgreSQL local:

```dotenv
PGHOST=localhost
PGPORT=5432
PGDATABASE=mercado
PGUSER=mercado_app
PGPASSWORD=troque-esta-senha
POOL_MAX=10
PREPARE_THRESHOLD=5
```

## Inicialização do banco

Crie o banco e o esquema:

```bash
uv run mercado banco criar
```

Se o esquema já existir e você quiser recriar tudo:

```bash
uv run mercado banco criar --recriar
```

O modo `--recriar` remove as tabelas, visões e dados atuais. Depois, carregue os dados de exemplo:

```bash
uv run mercado banco povoar --limpar
```

Esses dados incluem categorias, fornecedores, funcionários, produtos, lotes e movimentações usados nos exemplos e testes.

Para conferir a instalação:

```bash
uv run mercado categoria listar
uv run mercado relatorio painel-estoque
```

## Executar a CLI

Ver ajuda geral:

```bash
uv run mercado --help
uv run mercado produto --help
```

Saída em JSON:

```bash
uv run mercado --json categoria listar
uv run mercado --json relatorio estoque-baixo
```

Exemplos:

```bash
uv run mercado categoria criar --nome "Padaria"
uv run mercado categoria listar --nome "Padaria"

uv run mercado produto criar --nome "Café 500g" --categoria 1 --preco 19.90 --estoque-minimo 10
uv run mercado produto listar --categoria 1 --limite 10 --pagina 1

uv run mercado funcionario obter --id 1
uv run mercado funcionario obter --cpf 111.111.111-11

uv run mercado movimentacao entrada \
  --funcionario-id 2 --fornecedor-id 1 --produto 1 --lote 101 \
  --nf 9001 --qtd 10 --validade 2027-12-31

uv run mercado movimentacao venda \
  --funcionario-id 2 \
  --item 1:101:5 \
  --item 5:106:2

uv run mercado relatorio rastreabilidade --produto 1
uv run mercado relatorio validade --dias 45
uv run mercado relatorio fornecedores-categoria --categoria Alimentos
```

A CLI usa códigos de saída: `0` sucesso, `1` erro de domínio ou validação, `2` uso incorreto e `3` banco indisponível.

### Exemplos de saída

```text
$ uv run mercado banco criar
Esquema e visões criados.

$ uv run mercado banco povoar
Dados de exemplo carregados (11 produtos).

$ uv run mercado relatorio estoque-baixo
produto_id  produto                   categoria        estoque_minimo  estoque_total_atual  deficit_reposicao
----------  ------------------------  ---------------  --------------  -------------------  -----------------
11          Detergente Líquido 500ml  Limpeza          20              0                    20               
5           Shampoo Anticaspa 400ml   Higiene Pessoal  10              8                    2                

$ uv run mercado movimentacao saida --funcionario-id 2 --produto 2 --lote 112 --qtd 1 --motivo "Venda ao consumidor"
Erro: Lote 112 do produto 2 venceu em 2026-11-30; venda não permitida
```

## Executar a API

Modo de desenvolvimento:

```bash
uv run fastapi dev src/mercado/api.py
```

Modo servido diretamente:

```bash
uv run fastapi run src/mercado/api.py --host 0.0.0.0 --port 8000
```

A documentação fica disponível em:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

### Exemplos com `curl`

Listar categorias:

```bash
curl http://localhost:8000/categorias
```

Criar produto:

```bash
curl -i -X POST http://localhost:8000/produtos \
  -H 'Content-Type: application/json' \
  -d '{"nome":"Café 500g","categoria_id":1,"estoque_minimo":10,"preco":"19.90"}'
```

Consultar produto:

```bash
curl http://localhost:8000/produtos/1
```

Atualizar produto:

```bash
curl -X PATCH http://localhost:8000/produtos/1 \
  -H 'Content-Type: application/json' \
  -d '{"preco":"21.50"}'
```

Registrar venda:

```bash
curl -i -X POST http://localhost:8000/movimentacoes/vendas \
  -H 'Content-Type: application/json' \
  -d '{"funcionario":{"id":2},"itens":[{"produto_id":1,"num_lote":101,"qtd":2}]}'
```

Consultar relatórios:

```bash
curl 'http://localhost:8000/relatorios/estoque-baixo'
curl 'http://localhost:8000/relatorios/validade?dias=45&incluir_vencidos=false'
curl 'http://localhost:8000/relatorios/rastreabilidade/1'
curl 'http://localhost:8000/relatorios/fornecedores-categoria?categoria=Alimentos'
```

Os erros da API usam JSON no formato `{"erros":[...]}`. Os principais status são `422` para validação/regras, `404` para não encontrado, `409` para duplicidade/referência inválida e `503` para esquema ausente.

## Docker

O Compose inicia o PostgreSQL e a API:

```bash
cp .env.example .env
# Configure PGPASSWORD no .env antes de iniciar.
docker compose up --build -d
```

A API estará em `http://localhost:8000` e o PostgreSQL em `localhost:5432`. Os dados do banco ficam no volume `mercado_postgres`.

Inicialize o banco dentro do container:

```bash
docker compose exec api uv run mercado banco criar
docker compose exec api uv run mercado banco povoar --limpar
```

Comandos úteis:

```bash
docker compose ps
docker compose logs -f api
docker compose exec api uv run mercado categoria listar
docker compose exec db psql -U mercado_app -d mercado
```

Para reiniciar sem apagar os dados:

```bash
docker compose restart api
docker compose logs -f api
```

Para recriar bancos e volumes desde o início:

```bash
docker compose down -v
# ATENÇÃO: apaga todos os dados persistidos.
docker compose up --build -d
```

## Testes

Os testes usam PostgreSQL real e criam bancos temporários isolados. Configure `.env` ou as variáveis `PG*` antes de executar:

```bash
cp .env.example .env
uv sync --group dev
uv run pytest -q
```

Para executar um conjunto específico:

```bash
uv run pytest tests/test_validacao.py -q
uv run pytest tests/test_banco.py -q
uv run pytest tests/test_repositorios.py -q
uv run pytest tests/test_servicos.py -q
uv run pytest tests/test_cli.py -q
uv run pytest tests/test_api.py -q
```

Cada sessão cria bancos descartáveis e remove os bancos ao final. Os fixtures recarregam os dados de exemplo entre os testes que precisam do estado inicial.

Também pode-se executar o lint:

```bash
uv run ruff check .
uv run ruff format --check .
```

## Ambiente e banco em nuvem

Além de local/Docker, a aplicação aceita PostgreSQL gerenciado configurando `PG*` no ambiente ou `.env`. Exemplo:

```dotenv
PGHOST=servidor.exemplo.com
PGPORT=5432
PGDATABASE=mercado
PGUSER=mercado_app
PGPASSWORD=senha-do-provedor
PGSSLMODE=require
POOL_MAX=3
PREPARE_THRESHOLD=off
```

Use `PREPARE_THRESHOLD=off` quando o provedor usa pooler de conexão em modo transação. Não faça commit de `.env` ou de credenciais reais.

## Estrutura do banco

- `categoria`, `fornecedor`, `funcionario` e `produto`: entidades principais.
- `telefone_fornecedor` e `telefone_funcionario`: telefones relacionados por chave estrangeira.
- `lote`: entidade fraca com chave composta `(produto_id, num_lote)`.
- `movimentacao`: superclasse das movimentações.
- `entrada` e `saida`: especializações com chave estrangeira para `movimentacao`.

O SQL define chaves primárias, chaves naturais únicas, CHECK, índices e integridade referencial. As operações de entrada/venda são transacionais: uma falha desfaz a movimentação e o ajuste de estoque.

## Consultas e visões do TP2

Os relatórios disponíveis correspondem às consultas e visões adaptadas do TP2:

- Painel geral de estoque e validades.
- Auditoria geral de movimentações.
- Validade próxima e lotes vencidos.
- Rastreabilidade por produto.
- Produtos com estoque abaixo do mínimo (`LEFT JOIN`, `GROUP BY` e `HAVING`).
- Fornecedores homologados por categoria (sem `DISTINCT` desnecessário, pois `(fornecedor_id, numero)` já é único).
- Desempenho de fornecedores (`LEFT JOIN`, `GROUP BY` e `HAVING`).
- Produtos com preço acima da média e estoque disponível.
- Auditoria de perdas.
- Escalas e telefones de funcionários.

## Decisões de projeto

- **SQL explícito sem ORM:** consultas isoladas em `src/mercado/consultas/*.sql` e executadas nos repositórios com Psycopg 3 e `class_row`.
- **Chaves substitutas modernas (`IDENTITY`):** `categoria`, `fornecedor`, `funcionario`, `produto` e `movimentacao` substituíram `SEQUENCE`/`nextval` por `BIGINT GENERATED ALWAYS AS IDENTITY`, mantendo as chaves naturais (`nome`, `cnpj`, `cpf`) como `UNIQUE`.
- **Tipo enumerado para `escala`:** o tipo PostgreSQL `escala_trabalho` restringe os valores aceitos pelo banco, espelhado no DTO `Escala` em Pydantic.
- **Integridade sem cascata acidental (`ON DELETE RESTRICT`):** `telefone_fornecedor`, `telefone_funcionario`, `lote`, `entrada` e `saida` usam `ON DELETE RESTRICT` para impedir exclusões acidentais em cascata.
- **Transações com trava (`FOR UPDATE`):** entradas, saídas e vendas multi-item bloqueiam os lotes envolvidos, validam validade e saldo e executam tudo ou nada em uma única transação.
- **Documentos novos vs. referências:** cadastros novos conferem dígitos verificadores de CPF/CNPJ; referências conferem o formato (11 ou 14 dígitos) para compatibilidade com os dados de exemplo do TP2.

## Pacote de entrega

```bash
git archive -o trabalho_pratico_3.zip HEAD
```
