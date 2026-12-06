# Sistema de Consulta Médica

Sistema OLTP em Java 8 com interface console, JPA 2.1, Hibernate 5.2.10.Final e PostgreSQL.
Inclui Data Warehouse nos modelos estrela e floco de neve, ETL, consultas OLAP e mineração de dados.

## Requisitos

- JDK 8, Maven e PostgreSQL 11 ou superior, com cliente `psql` para o ETL.
- Python 3 com pandas, SQLAlchemy, scikit-learn e `psycopg2-binary` para mineração e benchmark.
- Para importar no Eclipse: **File → Import → Maven → Existing Maven Projects**.

## Configuração e execução

1. Crie o banco:

```sql
CREATE DATABASE sistema_consulta_medica;
```

2. Copie a configuração de exemplo:

```bash
cp .env.example .env
```

3. Preencha `DB_URL`, `DB_USER` e `DB_PASSWORD` no `.env`. Variáveis de ambiente têm prioridade.
4. Execute na raiz do projeto:

```bash
mvn -q compile exec:java
```

Na IDE, execute `br.com.sistemaconsulta.App` com JDK 8 e a raiz do projeto como diretório de trabalho.

A aplicação atualiza as tabelas e, se o banco estiver vazio, gera 200 pacientes, 100 especialidades,
5 clínicas e 2.000 consultas, além dos dados de apoio. Os novos endereços têm capital e UF coerentes.

## Funcionalidades

- **Pacientes:** CRUD, vínculo com convênio e buscas por nome ou convênio.
- **Médicos:** CRUD, resumo de salários por status e salários acima da média.
- **Consultas e relatórios:** buscas por status, período ou médico; filtros combinados; detalhes com
  prontuário; totais por status e por médico. Inclui consultas JPQL, NamedQuery e Criteria API.

Listagens e buscas usam páginas de 10 registros. Até 10 resultados são exibidos diretamente.
Na navegação: `1` avança, `2` retorna à página anterior e `0` volta ao menu.

## Data Warehouse e ETL

A tabela fato registra uma consulta por linha, com as dimensões Tempo, Paciente, Médico e Clínica.
As medidas incluem quantidade, valor bruto, desconto, valor líquido e tempo de espera.
O floco de neve separa Convênio e Especialidade em dimensões próprias.

Após executar a aplicação para criar e popular o OLTP, conecte-se pelo `psql` na raiz do projeto:

```bash
psql -h localhost -U usuario -d sistema_consulta_medica
```

Na primeira instalação:

```sql
\set ON_ERROR_STOP on
\i docs/sql/staging.sql
\i docs/sql/dw-estrela.sql
\i docs/sql/dw-floco-neve.sql
\i docs/sql/etl.sql
\i docs/sql/popular-complemento.sql
\i docs/sql/executar-etl.sql
```

Nas próximas cargas, execute apenas `popular-complemento.sql` e `executar-etl.sql`.
O complemento gera dados dummy de valores e espera e deve ser preenchido antes da carga.
O ETL insere novas consultas por ID, mantém o histórico do paciente com SCD Tipo 2 e registra
contagens e erros em `dw.log_etl`. Consultas já carregadas não são atualizadas.

O `psql` não lê o `.env` da aplicação. Execute a carga sem transação externa ou opção `-1`.
Mais detalhes em [Modelagem e ETL](docs/etl.md).

## Consultas OLAP

Com o DW carregado, execute no `psql`:

```sql
\i docs/sql/olap-consultas.sql
\i docs/sql/olap-benchmark.sql
```

As consultas incluem roll-up, drill-down, slice, dice e pivot. Ajuste os filtros aos dados carregados.
O benchmark compara OLTP, estrela e floco de neve. A coleta automática em CSV está em
[benchmark.py](docs/olap/benchmark.py), com parâmetros `--dsn`, `--execucoes` e `--saida`.

## Mineração de dados

A mineração usa uma árvore de decisão para classificar a faixa de preço das consultas a partir
dos dados do DW estrela. O script exibe a acurácia e as regras encontradas.

Com o DW carregado, ajuste a conexão em [arvore_descisao.py](arvore_descisao.py) e execute
na raiz do projeto:

```bash
python3 -m pip install pandas sqlalchemy scikit-learn psycopg2-binary
python3 arvore_descisao.py
```

O script não lê o `.env` da aplicação. A entrega deve incluir base utilizada, parâmetros,
resultados e pelo menos três conclusões de negócio.

## Modelagem

[Modelo relacional OLTP](docs/modelo-oltp.dbml) · [DDL PostgreSQL](docs/sql/oltp.sql)

[Modelo estrela](docs/modelo-estrela.dbml) · [DDL estrela](docs/sql/dw-estrela.sql)

[Modelo floco de neve](docs/modelo-floco-neve.dbml) · [DDL floco de neve](docs/sql/dw-floco-neve.sql)
