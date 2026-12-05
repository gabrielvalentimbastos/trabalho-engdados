-- =============================================================================
-- PARTE 3 - Passo 2: esquema estrela (dimensões + fato) e área de staging.
-- Executar conectado ao database dw_universidade como usuário master.
--
-- Fato: turma de graduação x professor (uma turma com 2 docentes gera 2 linhas).
-- Para contar alunos sem duplicar, agrupe por (fonte, id_turma_origem).
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS estrela;
CREATE SCHEMA IF NOT EXISTS stg;

-- ----------------------------------------------------------------- DIMENSÕES
CREATE TABLE IF NOT EXISTS estrela.dim_departamento (
    sk_departamento SERIAL PRIMARY KEY,
    cod_depto       VARCHAR(20)  NOT NULL UNIQUE,   -- sigla da unidade
    nome            VARCHAR(200),
    fonte           VARCHAR(20)  NOT NULL            -- UFS | UNIVERSIDADE
);

CREATE TABLE IF NOT EXISTS estrela.dim_semestre (
    sk_semestre SERIAL PRIMARY KEY,
    ano         SMALLINT NOT NULL,
    periodo     SMALLINT NOT NULL,
    CONSTRAINT uq_dim_semestre UNIQUE (ano, periodo)
);

CREATE TABLE IF NOT EXISTS estrela.dim_disciplina (
    sk_disciplina SERIAL PRIMARY KEY,
    codigo        VARCHAR(20)  NOT NULL UNIQUE,
    nome          VARCHAR(255) NOT NULL,
    cod_depto     VARCHAR(20),                       -- departamento responsável
    nome_depto    VARCHAR(200),
    cr_total      INT,                               -- número de créditos
    fonte         VARCHAR(20)  NOT NULL
);

CREATE TABLE IF NOT EXISTS estrela.dim_professor (
    sk_professor       SERIAL PRIMARY KEY,
    fonte              VARCHAR(20)  NOT NULL,
    chave_origem       VARCHAR(255) NOT NULL,        -- UFS: nome | UNIVERSIDADE: mat_professor
    nome               VARCHAR(255) NOT NULL,
    tipo_jornada       VARCHAR(30),                  -- 20h | 40h | DE
    formacao           VARCHAR(30),
    cod_depto_lotacao  VARCHAR(20),
    nome_depto_lotacao VARCHAR(200),
    CONSTRAINT uq_dim_professor UNIQUE (fonte, chave_origem)
);

-- ---------------------------------------------------------------------- FATO
CREATE TABLE IF NOT EXISTS estrela.fato_turma (
    sk_fato          BIGSERIAL PRIMARY KEY,
    fonte            VARCHAR(20)  NOT NULL,
    id_turma_origem  VARCHAR(100) NOT NULL,
    cod_turma        VARCHAR(30),
    sk_professor     INT REFERENCES estrela.dim_professor (sk_professor),
    sk_disciplina    INT NOT NULL REFERENCES estrela.dim_disciplina (sk_disciplina),
    sk_departamento  INT REFERENCES estrela.dim_departamento (sk_departamento),
    sk_semestre      INT NOT NULL REFERENCES estrela.dim_semestre (sk_semestre),
    qtd_matriculados INT,
    media_notas      NUMERIC(5,2),                   -- quando disponível
    qtd_aprovados    INT,                            -- nota >= 5 (quando disponível)
    qtd_reprovados   INT                             -- nota < 5  (quando disponível)
);
CREATE INDEX IF NOT EXISTS ix_fato_professor   ON estrela.fato_turma (sk_professor);
CREATE INDEX IF NOT EXISTS ix_fato_disciplina  ON estrela.fato_turma (sk_disciplina);
CREATE INDEX IF NOT EXISTS ix_fato_departamento ON estrela.fato_turma (sk_departamento);
CREATE INDEX IF NOT EXISTS ix_fato_semestre    ON estrela.fato_turma (sk_semestre);

-- ------------------------------------------------------------------- STAGING
-- Cópia crua das fontes (tudo texto nos arquivos, o tratamento acontece nas pipelines).
CREATE TABLE IF NOT EXISTS stg.ufs_unidade (
    id_unidade TEXT, nome TEXT, sigla TEXT, sigla_academica TEXT, id_unidade_responsavel TEXT,
    unidade_responsavel TEXT, id_unidade_gestora TEXT, unidade_gestora TEXT,
    id_gestora_academica TEXT, unidade_gestora_academica TEXT, tipo_organizacional TEXT,
    tipo_academica TEXT
);
CREATE TABLE IF NOT EXISTS stg.ufs_componente (
    id_componente TEXT, nivel TEXT, tipo_componente TEXT, codigo TEXT, nome TEXT,
    departamento TEXT, ch_total TEXT, cr_total TEXT, ativo TEXT
);
CREATE TABLE IF NOT EXISTS stg.ufs_docente (
    siape TEXT, nome TEXT, tipo_jornada_trabalho TEXT, formacao TEXT, vinculo TEXT,
    categoria TEXT, classe_funcional TEXT, lotacao TEXT, data_admissao TEXT
);
CREATE TABLE IF NOT EXISTS stg.ufs_turma (
    arquivo TEXT, linha BIGINT,
    componente_curricular TEXT, codigo_componente TEXT, codigo_turma TEXT, campus_turma TEXT,
    local TEXT, ano TEXT, periodo TEXT, data_inicio TEXT, data_fim TEXT, docentes TEXT,
    descricao_horario TEXT, total_solicitacoes TEXT, capacidade_aluno TEXT, matriculados TEXT,
    tipo TEXT, data_consolidacao TEXT, situacao_turma TEXT, modalidade_educacao TEXT
);
-- Fonte relacional (parte 1)
CREATE TABLE IF NOT EXISTS stg.uni_departamento (cod_depto TEXT, nome TEXT);
CREATE TABLE IF NOT EXISTS stg.uni_disciplina (
    cod_disc TEXT, nome TEXT, creditos INT, depto_responsavel TEXT
);
CREATE TABLE IF NOT EXISTS stg.uni_professor (
    mat_professor TEXT, nome TEXT, departamento TEXT, formacao TEXT, tipo_jornada TEXT
);
CREATE TABLE IF NOT EXISTS stg.uni_semestre (ano INT, semestre INT);
CREATE TABLE IF NOT EXISTS stg.uni_turma (
    id_turma INT, cod_disc TEXT, numero INT, ano INT, semestre INT, mat_professor TEXT
);
-- Fonte NoSQL (parte 2): métricas de notas calculadas a partir de turmas.matriculas
CREATE TABLE IF NOT EXISTS stg.mongo_turma_metricas (
    id_turma INT, qtd_matriculados INT, media_notas DOUBLE PRECISION,
    qtd_aprovados INT, qtd_reprovados INT
);

-- ------------------------------------------------- PERMISSÕES DO USUÁRIO DE ETL
GRANT CONNECT ON DATABASE dw_universidade TO etl_hop;
GRANT USAGE ON SCHEMA estrela, stg TO etl_hop;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA estrela, stg TO etl_hop;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA estrela TO etl_hop;

-- O professor pode consultar o resultado da carga (usuário criado em sql/00_usuario_professor.sql)
GRANT CONNECT ON DATABASE dw_universidade TO professor;
GRANT USAGE ON SCHEMA estrela TO professor;
GRANT SELECT ON ALL TABLES IN SCHEMA estrela TO professor;
