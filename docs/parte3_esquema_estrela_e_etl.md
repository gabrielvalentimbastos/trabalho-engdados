# Parte 3: Esquema estrela e ETL no Apache Hop

## 1. Modelo estrela

Assunto: turmas de graduação, com seus professores, disciplinas, departamentos e semestre.
O **grão** da fato é *uma turma × um professor*, porque uma turma pode ter vários
docentes. Para contar turmas ou alunos sem duplicar, agrupe por `(fonte, id_turma_origem)`.

```mermaid
erDiagram
    dim_professor    ||--o{ fato_turma : leciona
    dim_disciplina   ||--o{ fato_turma : "é da disciplina"
    dim_departamento ||--o{ fato_turma : "depto responsável"
    dim_semestre     ||--o{ fato_turma : "ofertada em"

    fato_turma {
        bigint sk_fato PK
        varchar fonte "UFS | UNIVERSIDADE"
        varchar id_turma_origem
        varchar cod_turma
        int sk_professor FK
        int sk_disciplina FK
        int sk_departamento FK
        int sk_semestre FK
        int qtd_matriculados
        numeric media_notas "quando disponível"
        int qtd_aprovados "nota >= 5"
        int qtd_reprovados "nota < 5"
    }
    dim_professor {
        int sk_professor PK
        varchar nome
        varchar tipo_jornada "20h | 40h | DE"
        varchar formacao
        varchar cod_depto_lotacao
        varchar nome_depto_lotacao
    }
    dim_disciplina {
        int sk_disciplina PK
        varchar codigo
        varchar nome
        varchar cod_depto "depto responsável"
        varchar nome_depto
        int cr_total
    }
    dim_departamento {
        int sk_departamento PK
        varchar cod_depto "sigla"
        varchar nome
    }
    dim_semestre {
        int sk_semestre PK
        smallint ano
        smallint periodo
    }
```

Todas as dimensões têm chave substituta (`sk_*`, `SERIAL`), chave natural com `UNIQUE`
(garante que a carga não duplique registros; o workflow esvazia o esquema estrela no início, então pode ser reexecutado) e a
coluna `fonte`. O DDL está em `sql/parte3_02_esquema_estrela.sql`.

## 2. Fontes integradas

| Fonte | O que fornece | Pipeline |
|---|---|---|
| `uni-csv-unidades-academicas-da-ufs.csv` | departamentos / unidades (sigla, nome) | p01 |
| `com-csv-componentes-curriculares-da-ufs.csv` | disciplinas (código, nome, departamento, `cr_total`); só nível **G** (graduação) | p01 |
| `doc-csv-docentes-da-ufs.csv` | professores (nome, jornada, formação, lotação) | p01 |
| `tur-csv-turmas-de-2020.csv` … `2026.csv` | turmas, docentes, matriculados | p01 |
| PostgreSQL / RDS, schema `universidade` (parte 1) | departamento, disciplina, professor + usuario, semestre, turma + leciona (inclui as linhas do CRUD) | p02 |
| MongoDB / EC2, coleção `turmas` (parte 2) | métricas de notas por turma (matrículas, média, aprovados, reprovados), calculadas com *aggregation pipeline* | p03 |

Os arquivos de Docentes e Componentes vieram do portal em `.xlsx`.
`scripts/xlsx_para_csv.py` gera os `.csv` equivalentes, que já estão em `hop/dados/`.

## 3. Regras de transformação

- **Departamento:** chave = sigla em maiúsculas. Prioridade: CSV de unidades, depois o
  banco universidade. Siglas usadas nos componentes mas ausentes do CSV (`CAA`, `UFS`)
  entram sem nome.
- **Disciplina:** só componentes de graduação (`nivel = 'G'`). Para código repetido,
  vale o registro ativo mais recente. Um código igual nas duas fontes é tratado como a
  mesma disciplina.
- **Professor:**
  - Jornada padronizada para o domínio do banco universidade: `DEDICAÇÃO EXCLUSIVA` vira
    `DE`, `40 HORAS SEMANAIS` vira `40h` e `20 HORAS SEMANAIS` vira `20h`.
  - Formação padronizada (`DOUTORADO` vira `Doutorado` etc.).
  - A lotação (nome por extenso) é casada com o CSV de unidades para obter a sigla.
  - Docentes citados nas turmas que não estão na planilha (substitutos, aposentados etc.)
    entram só com o nome.
  - No banco universidade, o nome vem de `usuario`.
- **Turmas UFS:** anos de 2020 a 2026, exceto as de situação `EXCLUIDA` ou `CANCELADA`, e
  apenas de disciplinas de graduação. O campo `docentes` (`"A, B"`) é quebrado em uma
  linha por professor. Os CSVs não trazem notas, então `media_notas`, `qtd_aprovados` e
  `qtd_reprovados` ficam `NULL` ("quando disponível"). O id de origem é arquivo + linha,
  porque a combinação disciplina/turma/ano/período se repete.
- **Turmas do banco universidade:** `turma` + `leciona` (PostgreSQL), com as métricas do
  MongoDB:
  - `qtd_matriculados`: tamanho de `matriculas`
  - `media_notas`: `$avg` das notas não nulas
  - `qtd_aprovados` / `qtd_reprovados`: notas `>= 5` / `< 5`
  - quando a turma não tem nenhuma nota lançada, as três últimas métricas ficam `NULL`

## 4. Pipelines e workflow (pasta `hop/`)

```
wf_carga_esquema_estrela.hwf
  Start
  -> Limpar staging e esquema estrela (SQL TRUNCATE)
  -> p01_staging_csv_ufs     (10 CSV Input -> Table Output)
  -> p02_staging_postgres    (5 Table Input [universidade_pg] -> Table Output)
  -> p03_staging_mongodb     (MongoDB Input com aggregation -> Table Output)
  -> p04_dim_departamento    (Table Input -> Table Output)
  -> p05_dim_semestre        (Table Input -> Table Output)
  -> p06_dim_disciplina      (Table Input -> Table Output)
  -> p07_dim_professor       (Table Input -> Table Output)
  -> p08_fato_turma          (Table Input com lookup das dimensões -> Table Output)
  -> Sucesso

wf_limpar_esquema_estrela.hwf   (esvazia dimensões e fato, para demonstrar a carga do zero)
```

Conexões (em `hop/metadata/`): `universidade_pg` (fonte relacional), `dw_estrela` (destino)
e `universidade_mongo` (fonte NoSQL). Todas usam variáveis: `${PG_HOST}`, `${ETL_USER}`,
`${MONGO_HOST}` etc.

Os arquivos `.hpl`/`.hwf` foram gerados por `scripts/gerar_hop.py` e podem ser abertos e
editados normalmente no Hop GUI.

## 5. Como executar no dia da apresentação

1. No AWS Academy, clicar em **Start Lab** (o EC2 do MongoDB só liga assim) e conferir
   o IP público do EC2. Se mudou, atualizar o `MONGO_URI` no `.env`.
2. Rodar `python scripts/configurar_hop.py`, que grava endpoint, IP e senha do `.env`
   no `hop/project-config.json`. O git ignora essa alteração local.
3. Abrir o Hop GUI e escolher **Add project**, com *Home folder* = pasta `hop/` do
   repositório. Se o Hop for 2.20 ou mais novo, instalar antes o plugin do MongoDB:
   `hop.bat marketplace apply -f <repo>\hop\plugin-mongodb.yaml`.
4. Rodar `wf_limpar_esquema_estrela.hwf` e mostrar as tabelas vazias.
5. Abrir e executar `wf_carga_esquema_estrela.hwf` (botão Run, configuração `local`).
   A carga leva cerca de 3 minutos.
6. Mostrar o resultado com as consultas de `sql/parte3_03_consultas_demo.sql`.

Pela linha de comando:
```
hop-run.bat -j universidade_dw -r local -f wf_carga_esquema_estrela.hwf
```
