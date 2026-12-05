# Parte 2: pesquisa de SGBDs NoSQL, escolha e projeto lógico no MongoDB

Trabalho prático de Engenharia de Dados. Esquema relacional de origem: `universidade`
(arquivo `sql/universidade-dump-engdados.sql`), com 16 tabelas.

## 1. Famílias de bancos NoSQL e suas representações

Os SGBDs relacionais, como o PostgreSQL, guardam os dados em tabelas normalizadas e
remontam as entidades complexas com junções (`JOIN`). Os bancos NoSQL se dividem em
quatro famílias principais:

| Família | Exemplos | Representação | Adequação ao domínio acadêmico |
|---|---|---|---|
| Chave-valor | Redis, DynamoDB | Pares `chave -> valor` opaco | Boa para cache e sessão. Não consulta atributos internos do valor. |
| Colunas largas (*wide-column*) | Cassandra, HBase | Linhas esparsas com famílias de colunas | Serve para escrita distribuída em grande volume e séries temporais. As consultas precisam ser modeladas antes. |
| Grafos | Neo4j | Nós e arestas com propriedades | Serve para redes e recomendação. Seria excessivo para cadastros e agregações. |
| Documentos | MongoDB, CouchDB | Documentos JSON/BSON com objetos aninhados e arrays | Representa bem entidades compostas (estudante e seus vínculos, turma e suas matrículas). |

## 2. Justificativa da escolha: MongoDB

- **Entidades compostas em um só documento.** Um estudante e seus vínculos, ou uma
  turma com professores, alocações e matrículas, cabem em uma estrutura hierárquica BSON.
- **Leitura local.** Com os filhos embutidos, o perfil completo de um aluno ou de uma
  turma sai em uma única consulta, sem junções.
- **Esquema flexível com governança.** O validador `$jsonSchema` impõe tipos,
  obrigatoriedade e domínios, e a estrutura pode evoluir sem `ALTER TABLE`.
- **Escalabilidade horizontal.** O MongoDB tem replicação e *sharding* nativos e roda em
  instâncias AWS EC2.
- **Ecossistema.** Há driver oficial para Python (`pymongo`) e conector no Apache Hop
  (MongoDB Input), usado na parte 3.

## 3. Métodos de mapeamento relacional para documentos

Aplicamos as duas estratégias clássicas de modelagem orientada a documentos:

- **Embutimento (*embedding*, desnormalização).** Usado em relacionamentos 1:N de
  composição, em que o filho só faz sentido dentro do pai e é lido junto com ele:
  - `vinculo` embutido em `estudantes.vinculos`
  - `plano` embutido em `projetos.planos`
  - `leciona`, `alocacao` e `cursa` embutidos em `turmas` (`professores`, `alocacoes`, `matriculas`)
- **Referenciamento (*referencing*, normalização).** Usado em entidades independentes,
  compartilhadas por várias coleções ou atualizadas de forma isolada. Guarda-se o
  identificador (`_id`) da outra coleção:
  - `estudantes.cpf` e `professores.cpf` referenciam `usuarios._id`
  - `estudantes.vinculos[].curso_id` referencia `cursos._id`
  - `professores.departamento`, `disciplinas.depto_responsavel` e `departamentos.chefe`
  - `turmas.cod_disc` referencia `disciplinas` e `turmas.(ano, semestre)` referencia `semestres`

A chave primária de cada tabela vira o `_id` da coleção, que no MongoDB é sempre único e
indexado. Chaves compostas viram um `_id` objeto (caso de `semestres`) ou um índice único
composto (caso de `plano`).

### Visão geral: 16 tabelas em 11 coleções

```mermaid
flowchart LR
  subgraph PG["PostgreSQL: 16 tabelas"]
    usuario; professor; departamento; curso; estudante; vinculo; disciplina; semestre
    sala; horario; turma; leciona; alocacao; cursa; projeto; plano
  end
  subgraph MG["MongoDB: 11 coleções"]
    usuarios; professores; departamentos; cursos; estudantes; disciplinas; semestres
    salas; horarios; turmas; projetos
  end
  usuario --> usuarios
  professor --> professores
  departamento --> departamentos
  curso --> cursos
  estudante --> estudantes
  vinculo -. embutido .-> estudantes
  disciplina --> disciplinas
  semestre --> semestres
  sala --> salas
  horario --> horarios
  turma --> turmas
  leciona -. embutido .-> turmas
  alocacao -. embutido .-> turmas
  cursa -. embutido .-> turmas
  projeto --> projetos
  plano -. embutido .-> projetos
```

| Tabela(s) relacional(is) | Coleção | `_id` | Estratégia |
|---|---|---|---|
| usuario | `usuarios` | cpf | Coleção própria (referenciada) |
| professor | `professores` | mat_professor | Coleção própria, referencia `usuarios` e `departamentos` |
| departamento | `departamentos` | cod_depto | Coleção própria |
| curso | `cursos` | idCurso | Coleção própria (referenciada pelos vínculos) |
| estudante + vinculo | `estudantes` | mat_estudante | Vínculos embutidos |
| disciplina | `disciplinas` | cod_disc | Coleção própria (auto-referência `pre_req`) |
| semestre | `semestres` | `{ano, semestre}` | Coleção própria, `_id` composto |
| sala | `salas` | id_sala | Coleção própria |
| horario | `horarios` | id_horario | Coleção própria |
| turma + leciona + alocacao + cursa | `turmas` | id_turma | Três tabelas associativas embutidas |
| projeto + plano | `projetos` | id_projeto | Planos embutidos |

## 4. Esquema de cada coleção

Notação: `?` indica campo que aceita `null` (coluna sem `NOT NULL`). Todas as coleções
são criadas com `validationLevel: strict` e `validationAction: error`, então um documento
que viola o esquema é rejeitado. O código está em `setup_mongodb.py`.

### 4.1 `usuarios` (tabela `usuario`)
| Campo | Tipo BSON | Restrição de origem |
|---|---|---|
| `_id` | long | `cpf` (PK) |
| `nome` | string (máx. 100) | `NOT NULL` |
| `data_nascimento?` | date | |
| `email?` | array de string | `VARCHAR[]` |
| `telefone?` | array de string | `VARCHAR[]` |
| `login?` | string (máx. 45) | `UNIQUE` (índice único parcial `uq_login`) |
| `senha?` | string (máx. 32) | |

```json
{ "_id": 22222222201, "nome": "Steve Jobs", "data_nascimento": ISODate("1990-03-05"),
  "email": ["steve@email.com", "steve@apple.com"], "telefone": null, "login": "steve", "senha": "s1" }
```

### 4.2 `professores` (tabela `professor`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | string (máx. 7) | `mat_professor` (PK, domínio `matricula`) |
| `cpf?` | long | FK para `usuarios`, `UNIQUE` (`uq_prof_cpf`) |
| `departamento?` | string (máx. 5) | FK para `departamentos` |
| `formacao?` | enum `Graduação, Especialização, Mestrado, Doutorado` | tipo `tipo_formacao` |
| `data_admissao?` | date | |
| `tipo_jornada_trabalho?` | enum `20h, 40h, DE` | tipo `tipo_jornada` |
| `salario?` | número | |

```json
{ "_id": "P100", "cpf": 11111111100, "departamento": "DCOMP", "formacao": "Doutorado",
  "data_admissao": null, "tipo_jornada_trabalho": "20h", "salario": 2000.0 }
```

### 4.3 `departamentos` (tabela `departamento`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | string (máx. 5) | `cod_depto` (PK) |
| `nome` | string (máx. 50) | `NOT NULL` |
| `chefe?` | string (máx. 7) | FK para `professores` |
| `orcamento?` | número, `exclusiveMinimum: 0` | `CHECK (orcamento > 0)` |
| `comissal?` | número | |

```json
{ "_id": "DCOMP", "nome": "Departamento de Computação", "chefe": "P100", "orcamento": 10000.0, "comissal": 1000.0 }
```

### 4.4 `cursos` (tabela `curso`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | int | `idCurso` (PK, `SERIAL`: o CRUD gera o próximo valor) |
| `nome` | string (máx. 100) | `NOT NULL` |
| `grau?` | enum `Bacharelado, Licenciatura Plena` | `tipo_grau` |
| `turno` | enum `Matutino, Vespertino, Noturno, Turno Indefinido` | `NOT NULL`, `tipo_turno` |
| `campus?` | string (máx. 100) | |
| `nivel?` | enum `Graduação, Mestrado, Doutorado, Lato` | `tipo_nivel` |

Índice único composto `uq_curso (nome, turno, campus, nivel)`, equivalente a `CONSTRAINT uq_curso`.

```json
{ "_id": 1, "nome": "Ciência da Computação", "grau": "Bacharelado", "turno": "Vespertino",
  "campus": "São Cristóvão", "nivel": "Graduação" }
```

### 4.5 `estudantes` (tabelas `estudante` + `vinculo`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | string (máx. 7) | `mat_estudante` (PK) |
| `cpf?` | long | FK para `usuarios`, `UNIQUE` (`uq_est_cpf`) |
| `mc?` | número entre -99 e 99 | `DECIMAL(2)` |
| `ano_ingresso?` | int | |
| `vinculos` | array de objetos | tabela `vinculo` embutida |
| `vinculos[].id_vinculo` | int | `idVinculo` (PK, índice único `uq_id_vinculo`) |
| `vinculos[].curso_id?` | int | FK para `cursos` (`ON DELETE SET NULL`) |
| `vinculos[].data_entrada?` / `data_saida?` | date | |
| `vinculos[].status?` | enum `Ativo, Cancelada, Formando, Graduado` | `status_estudante` |

```json
{ "_id": "E101", "cpf": 22222222201, "mc": 7.0, "ano_ingresso": 2021,
  "vinculos": [ { "id_vinculo": 1, "curso_id": 3, "data_entrada": null, "status": "Ativo", "data_saida": null } ] }
```

O vínculo é embutido porque pertence a um único estudante, é lido junto com ele e o
volume por estudante é pequeno.

### 4.6 `disciplinas` (tabela `disciplina`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | string (máx. 8) | `cod_disc` (PK) |
| `nome` | string (máx. 40) | `NOT NULL` |
| `pre_req?` | string (máx. 8) | FK para `disciplinas` (auto-relacionamento) |
| `creditos?` | int, mínimo 1 e máximo 11 | `CHECK (1 <= creditos AND creditos < 12)` |
| `depto_responsavel?` | string (máx. 5) | FK para `departamentos` |

```json
{ "_id": "COMP0213", "nome": "Estrutura de Dados II", "pre_req": "COMP0212", "creditos": 4, "depto_responsavel": "DCOMP" }
```

### 4.7 `semestres` (tabela `semestre`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id.ano` / `_id.semestre` | int | PK composta `(ano, semestre)` |
| `data_inicio?` / `data_fom?` | date | |

```json
{ "_id": { "ano": 2017, "semestre": 2 }, "data_inicio": null, "data_fom": null }
```

### 4.8 `salas` (tabela `sala`) e 4.9 `horarios` (tabela `horario`)
| Coleção | Campo | Tipo | Restrição |
|---|---|---|---|
| salas | `_id` | int | `id_sala` (PK) |
| salas | `descricao?` | string | |
| horarios | `_id` | int | `id_horario` (PK) |
| horarios | `dia` | string (máx. 15) | `NOT NULL` |
| horarios | `slot` | int | `NOT NULL` |

```json
{ "_id": 1, "descricao": "Lab 1 DCOMP" }
{ "_id": 1, "dia": "Segunda", "slot": 1 }
```
(O dump não insere linhas nessas tabelas. As coleções existem vazias, com o validador ativo.)

### 4.10 `turmas` (tabelas `turma` + `leciona` + `alocacao` + `cursa`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | int | `id_turma` (PK) |
| `cod_disc` | string (máx. 8) | `NOT NULL`, FK para `disciplinas` |
| `numero?`, `ano?`, `semestre?` | int | `(ano, semestre)` é FK para `semestres` |
| `professores` | array de string (matrícula) | tabela `leciona` |
| `alocacoes` | array de `{id_horario, id_sala?}` | tabela `alocacao`. `id_horario` obrigatório (PK) |
| `matriculas` | array de `{mat_estudante, nota?}` | tabela `cursa`. `mat_estudante` obrigatório (PK) |

Índices: `uq_turma (cod_disc, numero, semestre, ano)`, equivalente ao `UNIQUE` da tabela;
`uq_alocacao (alocacoes.id_horario, alocacoes.id_sala)`, equivalente ao
`UNIQUE(id_horario, id_sala)`; mais `ix_cursa_estudante` e `ix_leciona_professor` para
as verificações de integridade.

```json
{ "_id": 7, "cod_disc": "COMP0196", "numero": 1, "ano": 2017, "semestre": 2,
  "professores": ["P300"], "alocacoes": [],
  "matriculas": [ { "mat_estudante": "E102", "nota": 10.0 }, { "mat_estudante": "E104", "nota": 7.0 },
                  { "mat_estudante": "E109", "nota": 8.0 }, { "mat_estudante": "E112", "nota": 4.1 } ] }
```

As três tabelas associativas são embutidas porque só existem em função da turma, e a
consulta mais comum (a turma com docentes, horários e alunos e notas) passa a ler um
único documento. Essa coleção também é a fonte NoSQL das métricas da parte 3.

### 4.11 `projetos` (tabelas `projeto` + `plano`)
| Campo | Tipo | Restrição |
|---|---|---|
| `_id` | int | `id_projeto` (PK) |
| `descricao?` | string | |
| `planos` | array de `{mat_professor?, mat_estudante, ano}` | tabela `plano`. PK `(mat_estudante, ano)` vira o índice único `pk_plano` |

```json
{ "_id": 1, "descricao": "Projeto 1",
  "planos": [ { "mat_professor": "P100", "mat_estudante": "E103", "ano": 2018 },
              { "mat_professor": "P100", "mat_estudante": "E109", "ano": 2018 } ] }
```

## 5. Garantia das restrições no MongoDB

| Restrição relacional | Como é garantida no MongoDB |
|---|---|
| **Chave primária** | Campo `_id`, único e indexado por padrão. PK composta: `_id` objeto (`semestres`) ou índice único composto (`pk_plano`). |
| **UNIQUE** | `create_index(..., unique=True)`: `uq_login`, `uq_prof_cpf`, `uq_est_cpf`, `uq_curso`, `uq_turma`, `uq_alocacao`, `uq_id_vinculo`. Os índices de colunas que aceitam nulo usam `partialFilterExpression` para valer só quando há valor, como no PostgreSQL, que permite vários `NULL` em coluna `UNIQUE`. |
| **NOT NULL** | `required` do `$jsonSchema` junto com `bsonType` sem `"null"`. |
| **Domínio** (tipos, `ENUM`, `VARCHAR(n)`, `CHECK`) | `bsonType`, `enum`, `maxLength`, `minimum`/`maximum`/`exclusiveMinimum` no `$jsonSchema`. |
| **Integridade referencial** | O MongoDB não tem `FOREIGN KEY` entre coleções. A camada CRUD em Python (`crud_mongodb.py`) faz a verificação e reproduz as ações do esquema relacional (detalhes abaixo). |

Ações referenciais implementadas no CRUD:

| Operação | Verificação ou ação | Equivalente relacional |
|---|---|---|
| Inserir estudante | `cpf` precisa existir em `usuarios` | FK `estudante.cpf` |
| Inserir/atualizar vínculo | estudante e `curso_id` precisam existir | FKs de `vinculo` |
| Remover usuário | `cpf := null` em `estudantes` e `professores` | `ON DELETE SET NULL` |
| Remover curso | `vinculos[].curso_id := null` | `ON DELETE SET NULL` |
| Remover estudante | retira suas matrículas de `turmas.matriculas` | `cursa`: `ON DELETE CASCADE` |
| Remover estudante com plano | exclusão bloqueada | `plano.mat_estudante` faz parte da PK, então o `SET NULL` falharia no PostgreSQL |
| Remover estudante (vínculos) | os vínculos embutidos saem junto | simplificação do `SET NULL` em `vinculo` |

## 6. Implementação e execução

- `setup_mongodb.py`: cria as 11 coleções com validador e índices e migra as linhas
  das 16 tabelas do PostgreSQL (RDS), incluindo as inseridas pelo CRUD da parte 1.
- `crud_mongodb.py` / `main_mongodb.py`: CRUD de `usuarios`, `estudantes`, `vinculos` e
  `cursos`. O menu mostra o documento no banco após cada operação, e a demonstração
  automática também exercita violações de ENUM, de FK e de PK.
- O MongoDB roda numa instância AWS EC2. O passo a passo está em `docs/guia_aws.md`.
