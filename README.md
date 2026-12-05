# Trabalho prático de Engenharia de Dados: Universidade

Professor: André Britto de Carvalho

| Parte | Conteúdo | Onde está |
|---|---|---|
| 1. CRUD relacional | PostgreSQL (AWS RDS), CRUD de `usuario`, `professor`, `turma` e `leciona` | `setup_postgres.py`, `crud_postgres.py`, `main_postgres.py` |
| 2. Mapeamento e CRUD NoSQL | MongoDB (AWS EC2). 16 tabelas mapeadas em 11 coleções com `$jsonSchema`. CRUD de `usuarios`, `estudantes`, `vinculos` e `cursos` | `setup_mongodb.py`, `crud_mongodb.py`, `main_mongodb.py`, [relatório](docs/relatorio_parte2_mapeamento_mongodb.md) |
| 3. Integração de dados | Esquema estrela no RDS + pipelines e workflow no Apache Hop | `sql/parte3_*.sql`, `hop/`, [documentação](docs/parte3_esquema_estrela_e_etl.md) |

O esquema relacional usado é o da disciplina: [`sql/universidade-dump-engdados.sql`](sql/universidade-dump-engdados.sql).

## Vídeos

- Parte 1 (CRUD PostgreSQL): https://www.youtube.com/watch?v=Iv9eV3P5GBM
- Parte 2 (CRUD MongoDB): https://www.youtube.com/watch?v=DSG33inJFAE

## Preparação

```bash
pip install -r requirements.txt
cp .env.example .env      # preencha com os endpoints e senhas da AWS
```
Para criar o RDS, o EC2 com MongoDB e o banco do esquema estrela, siga o [guia AWS](docs/guia_aws.md).

## Parte 1: CRUD relacional (PostgreSQL)

```bash
python main_postgres.py
```
- Opção **0**: cria o schema `universidade` com as 16 tabelas e os dados do dump.
- Opções **1 a 4**: inserir, listar, atualizar e remover em `usuario`, `professor`, `turma` e `leciona`.
- Opção **D**: demonstração automática (INSERT → READ → UPDATE → DELETE nas quatro tabelas).

O usuário de acesso do professor (`professor` / `professor`) é criado com
[`sql/00_usuario_professor.sql`](sql/00_usuario_professor.sql), depois da opção 0.

Depois de cada operação o programa consulta o banco e mostra a linha afetada. É o efeito
da operação, pedido no vídeo.

## Parte 2: MongoDB

```bash
python main_mongodb.py
```
- Opção **0**: cria as 11 coleções (validador `$jsonSchema` + índices únicos) e migra as
  linhas das 16 tabelas do PostgreSQL, inclusive as inseridas pelo CRUD da parte 1.
- Opções **1 a 4**: CRUD de `usuarios`, `estudantes`, `vinculos` (embutidos em
  estudantes) e `cursos`, com verificação de integridade referencial.
- Opção **D**: demonstração automática, que também mostra o banco rejeitando um ENUM
  inválido, uma FK inexistente e uma PK duplicada.

## Parte 3: Apache Hop

1. Crie o database `dw_universidade`, o usuário `etl_hop` e as tabelas
   (`sql/parte3_01_*.sql` e `sql/parte3_02_*.sql`).
2. Coloque `ETL_PASSWORD` no `.env` e rode `python scripts/configurar_hop.py`. Ele
   preenche as conexões do Hop (`hop/project-config.json`) com os valores do `.env`,
   sem enviar as credenciais ao git.
3. No Hop GUI, crie o projeto `universidade_dw` apontando para a pasta `hop/`.
4. Execute `hop/wf_carga_esquema_estrela.hwf`.

No Hop 2.20 ou mais novo, o plugin do MongoDB é opcional. Para instalar, rode na pasta
do Hop: `hop.bat marketplace apply -f <repo>\hop\plugin-mongodb.yaml`.

Mais detalhes (modelo, regras de transformação e roteiro da apresentação) estão em
[docs/parte3_esquema_estrela_e_etl.md](docs/parte3_esquema_estrela_e_etl.md).

## Estrutura

```
config.py                  conexões (lê o .env)
setup_postgres.py          carrega o dump no RDS
crud_postgres.py           parte 1: funções de CRUD
main_postgres.py           parte 1: menu e demonstração
setup_mongodb.py           parte 2: coleções, validadores, índices e migração
crud_mongodb.py            parte 2: funções de CRUD + integridade referencial
main_mongodb.py            parte 2: menu e demonstração
sql/                       dump da disciplina e scripts da parte 3
hop/                       projeto Apache Hop (pipelines, workflows, conexões, dados CSV)
scripts/                   conversão xlsx -> csv e gerador dos arquivos do Hop
docs/                      relatório da parte 2, documentação da parte 3, guia AWS
```
