"""Gera o projeto Apache Hop da parte 3 (pipelines .hpl, workflows .hwf e metadados).

Os arquivos gerados ficam em hop/ e podem ser abertos e editados normalmente no Hop GUI.
Este script só existe para manter o XML consistente; rode-o de novo se alterar algo aqui.

    python scripts/gerar_hop.py
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

HOP = Path(__file__).resolve().parent.parent / "hop"
DATA = "2026/12/05 12:00:00.000"

CONN_PG = "universidade_pg"     # fonte relacional (parte 1)
CONN_DW = "dw_estrela"          # destino: esquema estrela
CONN_MONGO = "universidade_mongo"  # fonte NoSQL (parte 2)


def e(texto):
    return escape(str(texto), {'"': "&quot;"})


# ----------------------------------------------------------------------------- transforms
def _transform(nome, tipo, corpo, x, y):
    return f"""  <transform>
    <name>{e(nome)}</name>
    <type>{tipo}</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
{corpo}
    <attributes/>
    <GUI>
      <xloc>{x}</xloc>
      <yloc>{y}</yloc>
    </GUI>
  </transform>
"""


def csv_input(nome, arquivo, campos, x, y, com_arquivo_e_linha=False):
    fields = "".join(f"""      <field>
        <name>{e(c)}</name>
        <type>String</type>
        <format/>
        <currency/>
        <decimal/>
        <group/>
        <length>-1</length>
        <precision>-1</precision>
        <trim_type>both</trim_type>
      </field>
""" for c in campos)
    corpo = f"""    <filename>${{PROJECT_HOME}}/dados/{e(arquivo)}</filename>
    <filename_field>{"arquivo" if com_arquivo_e_linha else ""}</filename_field>
    <rownum_field>{"linha" if com_arquivo_e_linha else ""}</rownum_field>
    <include_filename>{"Y" if com_arquivo_e_linha else "N"}</include_filename>
    <separator>,</separator>
    <enclosure>&quot;</enclosure>
    <header>Y</header>
    <buffer_size>50000</buffer_size>
    <schemaDefinitionName/>
    <lazy_conversion>N</lazy_conversion>
    <add_filename_result>N</add_filename_result>
    <parallel>N</parallel>
    <newline_possible>Y</newline_possible>
    <encoding>UTF-8</encoding>
    <fields>
{fields}    </fields>"""
    return _transform(nome, "CSVInput", corpo, x, y)


def table_input(nome, conexao, sql, x, y):
    corpo = f"""    <connection>{conexao}</connection>
    <sql>{e(sql.strip())}</sql>
    <limit>0</limit>
    <lookup/>
    <execute_each_row>N</execute_each_row>
    <variables_active>N</variables_active>"""
    return _transform(nome, "TableInput", corpo, x, y)


def table_output(nome, conexao, schema, tabela, x, y, truncar=False):
    corpo = f"""    <commit>1000</commit>
    <connection>{conexao}</connection>
    <fields/>
    <return_field/>
    <ignore_errors>N</ignore_errors>
    <only_when_have_rows>N</only_when_have_rows>
    <partitioning_daily>N</partitioning_daily>
    <partitioning_enabled>N</partitioning_enabled>
    <partitioning_field/>
    <partitioning_monthly>Y</partitioning_monthly>
    <return_keys>N</return_keys>
    <schema>{schema}</schema>
    <specify_fields>N</specify_fields>
    <table>{tabela}</table>
    <tablename_field/>
    <tablename_in_field>N</tablename_in_field>
    <tablename_in_table>Y</tablename_in_table>
    <truncate>{"Y" if truncar else "N"}</truncate>
    <use_batch>Y</use_batch>"""
    return _transform(nome, "TableOutput", corpo, x, y)


def insert_update(nome, conexao, schema, tabela, chaves, atualizar, x, y):
    keys = "".join(f"""        <key>
          <name>{c}</name>
          <field>{c}</field>
          <condition>=</condition>
          <name2/>
        </key>
""" for c in chaves)
    values = "".join(f"""        <value>
          <name>{c}</name>
          <rename>{c}</rename>
          <update>{"Y" if c in atualizar else "N"}</update>
        </value>
""" for c in chaves + atualizar)
    corpo = f"""    <connection>{conexao}</connection>
    <commit>500</commit>
    <update_bypassed>N</update_bypassed>
    <lookup>
      <schema>{schema}</schema>
      <table>{tabela}</table>
{keys}{values}    </lookup>"""
    return _transform(nome, "InsertUpdate", corpo, x, y)


def mongo_input(nome, conexao, colecao, pipeline, campos, x, y):
    fields = "".join(f"""      <mongo_field>
        <field_name>{n}</field_name>
        <field_path>{n}</field_path>
        <field_type>{t}</field_type>
      </mongo_field>
""" for n, t in campos)
    corpo = f"""    <connection>{conexao}</connection>
    <fields_name/>
    <collection>{colecao}</collection>
    <json_field_name>json</json_field_name>
    <json_query>{e(pipeline.strip())}</json_query>
    <output_json>N</output_json>
    <query_is_pipeline>Y</query_is_pipeline>
    <execute_for_each_row>N</execute_for_each_row>
    <mongo_fields>
{fields}    </mongo_fields>"""
    return _transform(nome, "MongoDbInput", corpo, x, y)


def pipeline(nome, descricao, transforms, hops):
    ordem = "".join(f"""    <hop>
      <from>{e(a)}</from>
      <to>{e(b)}</to>
      <enabled>Y</enabled>
    </hop>
""" for a, b in hops)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<pipeline>
  <info>
    <name>{nome}</name>
    <name_sync_with_filename>Y</name_sync_with_filename>
    <description>{e(descricao)}</description>
    <extended_description/>
    <pipeline_version/>
    <pipeline_type>Normal</pipeline_type>
    <pipeline_status>0</pipeline_status>
    <parameters>
    </parameters>
    <capture_transform_performance>N</capture_transform_performance>
    <transform_performance_capturing_delay>1000</transform_performance_capturing_delay>
    <transform_performance_capturing_size_limit>100</transform_performance_capturing_size_limit>
    <created_user>-</created_user>
    <created_date>{DATA}</created_date>
    <modified_user>-</modified_user>
    <modified_date>{DATA}</modified_date>
  </info>
  <notepads>
  </notepads>
  <order>
{ordem}  </order>
{"".join(transforms)}  <transform_error_handling>
  </transform_error_handling>
  <attributes/>
</pipeline>
"""
    (HOP / "pipelines" / f"{nome}.hpl").write_text(xml, encoding="utf-8")


# ----------------------------------------------------------------------------- workflow
def _acao(nome, tipo, corpo, x, y):
    return f"""    <action>
      <name>{e(nome)}</name>
      <description/>
      <type>{tipo}</type>
      <attributes/>
{corpo}
      <parallel>N</parallel>
      <xloc>{x}</xloc>
      <yloc>{y}</yloc>
      <attributes_hac/>
    </action>
"""


def acao_start(x, y):
    return _acao("Start", "SPECIAL", """      <repeat>N</repeat>
      <schedulerType>0</schedulerType>
      <intervalSeconds>0</intervalSeconds>
      <intervalMinutes>60</intervalMinutes>
      <hour>12</hour>
      <minutes>0</minutes>
      <weekDay>1</weekDay>
      <DayOfMonth>1</DayOfMonth>""", x, y)


def acao_sql(nome, conexao, sql, x, y):
    return _acao(nome, "SQL", f"""      <sql>{e(sql.strip())}</sql>
      <useVariableSubstitution>F</useVariableSubstitution>
      <sqlfromfile>F</sqlfromfile>
      <sqlfilename/>
      <sendOneStatement>F</sendOneStatement>
      <connection>{conexao}</connection>""", x, y)


def acao_pipeline(nome, arquivo, x, y):
    return _acao(nome, "PIPELINE", f"""      <filename>${{PROJECT_HOME}}/pipelines/{arquivo}.hpl</filename>
      <params_from_previous>N</params_from_previous>
      <exec_per_row>N</exec_per_row>
      <clear_rows>N</clear_rows>
      <clear_files>N</clear_files>
      <set_logfile>N</set_logfile>
      <logfile/>
      <logext/>
      <add_date>N</add_date>
      <add_time>N</add_time>
      <loglevel>Basic</loglevel>
      <set_append_logfile>N</set_append_logfile>
      <wait_until_finished>Y</wait_until_finished>
      <follow_abort_remote>N</follow_abort_remote>
      <create_parent_folder>N</create_parent_folder>
      <run_configuration>local</run_configuration>
      <parameters>
        <pass_all_parameters>Y</pass_all_parameters>
      </parameters>""", x, y)


def acao_sucesso(x, y):
    return _acao("Sucesso", "SUCCESS", "", x, y)


def workflow(nome, descricao, acoes, hops):
    hx = ""
    for i, (a, b) in enumerate(hops):
        inicio = a == "Start"
        hx += f"""    <hop>
      <from>{e(a)}</from>
      <to>{e(b)}</to>
      <enabled>Y</enabled>
      <evaluation>Y</evaluation>
      <unconditional>{"Y" if inicio else "N"}</unconditional>
    </hop>
"""
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<workflow>
  <name>{nome}</name>
  <name_sync_with_filename>Y</name_sync_with_filename>
  <description>{e(descricao)}</description>
  <extended_description/>
  <workflow_version/>
  <created_user>-</created_user>
  <created_date>{DATA}</created_date>
  <modified_user>-</modified_user>
  <modified_date>{DATA}</modified_date>
  <parameters>
  </parameters>
  <actions>
{"".join(acoes)}  </actions>
  <hops>
{hx}  </hops>
  <notepads>
  </notepads>
  <attributes/>
</workflow>
"""
    (HOP / f"{nome}.hwf").write_text(xml, encoding="utf-8")


# ============================================================================= SQL das etapas
COLS_UNIDADE = ["id_unidade", "nome", "sigla", "sigla_academica", "id_unidade_responsavel",
                "unidade_responsavel", "id_unidade_gestora", "unidade_gestora", "id_gestora_academica",
                "unidade_gestora_academica", "tipo_organizacional", "tipo_academica"]
COLS_COMPONENTE = ["id_componente", "nivel", "tipo_componente", "codigo", "nome", "departamento",
                   "ch_total", "cr_total", "ativo"]
COLS_DOCENTE = ["siape", "nome", "tipo_jornada_trabalho", "formacao", "vinculo", "categoria",
                "classe_funcional", "lotacao", "data_admissao"]
COLS_TURMA = ["componente_curricular", "codigo_componente", "codigo_turma", "campus_turma", "local",
              "ano", "periodo", "data_inicio", "data_fim", "docentes", "descricao_horario",
              "total_solicitacoes", "capacidade_aluno", "matriculados", "tipo", "data_consolidacao",
              "situacao_turma", "modalidade_educacao"]
ANOS = range(2020, 2027)

# ---- fonte relacional (parte 1): lida com o usuário etl_hop
SQL_PG = {
    "uni_departamento": "SELECT cod_depto, nome FROM universidade.departamento",
    "uni_disciplina": """SELECT cod_disc, nome, creditos::int AS creditos, depto_responsavel
FROM universidade.disciplina""",
    "uni_professor": """SELECT p.mat_professor, u.nome, p.departamento,
       p.formacao::text AS formacao, p.tipo_jornada_trabalho::text AS tipo_jornada
FROM universidade.professor p
LEFT JOIN universidade.usuario u ON u.cpf = p.cpf""",
    "uni_semestre": "SELECT ano::int AS ano, semestre::int AS semestre FROM universidade.semestre",
    "uni_turma": """SELECT t.id_turma, t.cod_disc, t.numero, t.ano::int AS ano, t.semestre::int AS semestre,
       l.mat_professor
FROM universidade.turma t
LEFT JOIN universidade.leciona l ON l.id_turma = t.id_turma""",
}

# ---- fonte NoSQL (parte 2): métricas por turma a partir das matrículas embutidas
MONGO_PIPELINE = """
{ "$project": {
    "_id": 0,
    "id_turma": "$_id",
    "qtd_matriculados": { "$size": "$matriculas" },
    "media_notas": { "$avg": "$matriculas.nota" },
    "qtd_aprovados": { "$size": { "$filter": { "input": "$matriculas", "as": "m",
        "cond": { "$and": [ { "$ne": [ "$$m.nota", null ] }, { "$gte": [ "$$m.nota", 5 ] } ] } } } },
    "qtd_reprovados": { "$size": { "$filter": { "input": "$matriculas", "as": "m",
        "cond": { "$and": [ { "$ne": [ "$$m.nota", null ] }, { "$lt": [ "$$m.nota", 5 ] } ] } } } },
    "qtd_com_nota": { "$size": { "$filter": { "input": "$matriculas", "as": "m",
        "cond": { "$ne": [ "$$m.nota", null ] } } } }
} },
{ "$project": {
    "id_turma": 1, "qtd_matriculados": 1, "media_notas": 1,
    "qtd_aprovados":  { "$cond": [ { "$gt": [ "$qtd_com_nota", 0 ] }, "$qtd_aprovados",  null ] },
    "qtd_reprovados": { "$cond": [ { "$gt": [ "$qtd_com_nota", 0 ] }, "$qtd_reprovados", null ] }
} }
"""
MONGO_CAMPOS = [("id_turma", "Integer"), ("qtd_matriculados", "Integer"), ("media_notas", "Number"),
                ("qtd_aprovados", "Integer"), ("qtd_reprovados", "Integer")]

# ---- dimensões (lidas do staging no próprio DW)
SQL_DIM_DEPARTAMENTO = """
-- Integra departamentos/unidades: CSV de Unidades Acadêmicas (UFS) + tabela departamento (parte 1)
-- + siglas usadas nos componentes curriculares que não constam no CSV de unidades.
SELECT DISTINCT ON (cod_depto) cod_depto, nome, fonte
FROM (
    SELECT upper(trim(sigla)) AS cod_depto, trim(nome) AS nome, 'UFS' AS fonte, 1 AS prioridade
    FROM stg.ufs_unidade WHERE coalesce(trim(sigla), '') <> ''
    UNION ALL
    SELECT upper(trim(cod_depto)), trim(nome), 'UNIVERSIDADE', 2 FROM stg.uni_departamento
    UNION ALL
    SELECT DISTINCT upper(trim(departamento)), NULL, 'UFS', 3
    FROM stg.ufs_componente WHERE nivel = 'G' AND coalesce(trim(departamento), '') <> ''
) d
ORDER BY cod_depto, prioridade
"""

SQL_DIM_SEMESTRE = """
-- Semestres das turmas UFS (2020-2026) + semestres e turmas do banco universidade
SELECT DISTINCT ano, periodo FROM (
    SELECT ano::smallint AS ano, periodo::smallint AS periodo
    FROM stg.ufs_turma
    WHERE ano ~ '^[0-9]{4}$' AND periodo ~ '^[0-9]+$' AND ano::int BETWEEN 2020 AND 2026
    UNION
    SELECT ano::smallint, semestre::smallint FROM stg.uni_semestre
    UNION
    SELECT ano::smallint, semestre::smallint FROM stg.uni_turma
    WHERE ano IS NOT NULL AND semestre IS NOT NULL
) s
ORDER BY ano, periodo
"""

SQL_DIM_DISCIPLINA = """
-- Componentes curriculares de GRADUAÇÃO (nível G) da UFS + disciplinas do banco universidade.
-- Mesmo código nas duas fontes = mesma disciplina (prevalece o cadastro oficial da UFS).
SELECT DISTINCT ON (x.codigo) x.codigo, x.nome, x.cod_depto, d.nome AS nome_depto, x.cr_total, x.fonte
FROM (
    SELECT * FROM (
        SELECT DISTINCT ON (upper(trim(codigo)))
               upper(trim(codigo)) AS codigo, trim(nome) AS nome,
               upper(nullif(trim(departamento), '')) AS cod_depto,
               CASE WHEN cr_total ~ '^[0-9]+(\\.[0-9]+)?$' THEN round(cr_total::numeric)::int END AS cr_total,
               'UFS' AS fonte, 1 AS prioridade
        FROM stg.ufs_componente
        WHERE nivel = 'G' AND coalesce(trim(codigo), '') <> ''
        ORDER BY upper(trim(codigo)), (ativo = 't') DESC, id_componente::bigint DESC
    ) u
    UNION ALL
    SELECT upper(trim(cod_disc)), trim(nome), upper(trim(depto_responsavel)), creditos, 'UNIVERSIDADE', 2
    FROM stg.uni_disciplina
) x
LEFT JOIN estrela.dim_departamento d ON d.cod_depto = x.cod_depto
ORDER BY x.codigo, x.prioridade
"""

JORNADA_CASE = """CASE upper(trim({c}))
             WHEN 'DEDICAÇÃO EXCLUSIVA' THEN 'DE' WHEN 'DE' THEN 'DE'
             WHEN '40 HORAS SEMANAIS'   THEN '40h' WHEN '40H' THEN '40h'
             WHEN '20 HORAS SEMANAIS'   THEN '20h' WHEN '20H' THEN '20h'
             ELSE nullif(trim({c}), '') END"""
FORMACAO_CASE = """CASE upper(trim({c}))
             WHEN 'DOUTORADO' THEN 'Doutorado' WHEN 'PÓS-DOUTORADO' THEN 'Pós-Doutorado'
             WHEN 'MESTRADO' THEN 'Mestrado' WHEN 'ESPECIALIZAÇÃO' THEN 'Especialização'
             WHEN 'GRADUAÇÃO' THEN 'Graduação' WHEN 'SEM TITULAÇÃO' THEN 'Sem titulação'
             ELSE nullif(trim({c}), '') END"""

SQL_DIM_PROFESSOR = f"""
-- Professores: planilha de Docentes UFS + docentes citados nas turmas UFS e ausentes da planilha
-- + professores do banco universidade (nome vem de usuario). Jornada e formação padronizadas.
WITH unidade AS (
    SELECT DISTINCT ON (upper(trim(nome))) upper(trim(nome)) AS nome_up, upper(trim(sigla)) AS sigla
    FROM stg.ufs_unidade ORDER BY upper(trim(nome)), id_unidade
), docente AS (
    SELECT DISTINCT ON (upper(trim(nome))) * FROM stg.ufs_docente
    WHERE coalesce(trim(nome), '') <> '' ORDER BY upper(trim(nome))
), citado AS (
    SELECT DISTINCT upper(trim(p)) AS nome
    FROM stg.ufs_turma t
    CROSS JOIN LATERAL regexp_split_to_table(t.docentes, '\\s*,\\s*') AS p
    WHERE coalesce(trim(p), '') <> ''
)
SELECT 'UFS' AS fonte, upper(trim(d.nome)) AS chave_origem, trim(d.nome) AS nome,
       {JORNADA_CASE.format(c="d.tipo_jornada_trabalho")} AS tipo_jornada,
       {FORMACAO_CASE.format(c="d.formacao")} AS formacao,
       u.sigla AS cod_depto_lotacao, trim(d.lotacao) AS nome_depto_lotacao
FROM docente d LEFT JOIN unidade u ON u.nome_up = upper(trim(d.lotacao))
UNION ALL
SELECT 'UFS', c.nome, c.nome, NULL, NULL, NULL, NULL
FROM citado c
WHERE NOT EXISTS (SELECT 1 FROM docente d WHERE upper(trim(d.nome)) = c.nome)
UNION ALL
SELECT 'UNIVERSIDADE', p.mat_professor, coalesce(p.nome, p.mat_professor),
       {JORNADA_CASE.format(c="p.tipo_jornada")}, {FORMACAO_CASE.format(c="p.formacao")},
       upper(p.departamento), dep.nome
FROM stg.uni_professor p
LEFT JOIN stg.uni_departamento dep ON dep.cod_depto = p.departamento
"""

SQL_FATO = """
-- Turmas de graduação x professor, com as chaves substitutas das dimensões.
WITH ufs AS (       -- turmas UFS 2020-2026 (exceto excluídas/canceladas), uma linha por docente
    SELECT 'UFS'::varchar AS fonte,
           regexp_replace(t.arquivo, '^.*[\\\\/]', '') || ':' || t.linha AS id_turma_origem,
           trim(t.codigo_turma) AS cod_turma,
           nullif(upper(trim(p)), '') AS prof,
           upper(trim(t.codigo_componente)) AS cod_disc,
           t.ano::int AS ano, t.periodo::int AS periodo,
           CASE WHEN t.matriculados ~ '^[0-9]+$' THEN t.matriculados::int END AS qtd_matriculados
    FROM stg.ufs_turma t
    LEFT JOIN LATERAL regexp_split_to_table(coalesce(t.docentes, ''), '\\s*,\\s*') AS p ON true
    WHERE t.ano ~ '^[0-9]{4}$' AND t.periodo ~ '^[0-9]+$' AND t.ano::int BETWEEN 2020 AND 2026
      AND upper(coalesce(t.situacao_turma, '')) NOT IN ('EXCLUIDA', 'CANCELADA')
)
SELECT DISTINCT u.fonte, u.id_turma_origem, u.cod_turma,
       dp.sk_professor, dd.sk_disciplina, dep.sk_departamento, ds.sk_semestre,
       u.qtd_matriculados,
       NULL::numeric AS media_notas, NULL::int AS qtd_aprovados, NULL::int AS qtd_reprovados
FROM ufs u
JOIN estrela.dim_disciplina dd ON dd.codigo = u.cod_disc AND dd.fonte = 'UFS'   -- só graduação
JOIN estrela.dim_semestre ds ON ds.ano = u.ano AND ds.periodo = u.periodo
LEFT JOIN estrela.dim_departamento dep ON dep.cod_depto = dd.cod_depto
LEFT JOIN estrela.dim_professor dp ON dp.fonte = 'UFS' AND dp.chave_origem = u.prof

UNION ALL

-- Turmas do banco universidade (parte 1, inclui as inseridas pelo CRUD)
-- com métricas de notas vindas do MongoDB (parte 2)
SELECT 'UNIVERSIDADE', t.id_turma::text,
       'TURMA ' || lpad(coalesce(t.numero::text, '-'), 2, '0'),
       dp.sk_professor, dd.sk_disciplina, dep.sk_departamento, ds.sk_semestre,
       coalesce(m.qtd_matriculados, 0),
       round(m.media_notas::numeric, 2), m.qtd_aprovados, m.qtd_reprovados
FROM stg.uni_turma t
JOIN estrela.dim_disciplina dd ON dd.codigo = upper(trim(t.cod_disc))
JOIN estrela.dim_semestre ds ON ds.ano = t.ano AND ds.periodo = t.semestre
LEFT JOIN stg.uni_disciplina ud ON ud.cod_disc = t.cod_disc
LEFT JOIN estrela.dim_departamento dep ON dep.cod_depto = upper(trim(ud.depto_responsavel))
LEFT JOIN estrela.dim_professor dp ON dp.fonte = 'UNIVERSIDADE' AND dp.chave_origem = t.mat_professor
LEFT JOIN stg.mongo_turma_metricas m ON m.id_turma = t.id_turma
"""

SQL_LIMPAR_STAGING = """
TRUNCATE TABLE stg.ufs_unidade, stg.ufs_componente, stg.ufs_docente, stg.ufs_turma,
               stg.uni_departamento, stg.uni_disciplina, stg.uni_professor, stg.uni_semestre,
               stg.uni_turma, stg.mongo_turma_metricas;
TRUNCATE TABLE estrela.fato_turma, estrela.dim_professor, estrela.dim_disciplina,
               estrela.dim_departamento, estrela.dim_semestre;
"""

SQL_LIMPAR_ESTRELA = """
TRUNCATE TABLE estrela.fato_turma, estrela.dim_professor, estrela.dim_disciplina,
               estrela.dim_departamento, estrela.dim_semestre;
"""


def gerar():
    (HOP / "pipelines").mkdir(parents=True, exist_ok=True)

    # ---------------- 01: arquivos CSV do dados.ufs.br -> staging
    t, h = [], []
    t.append(csv_input("CSV Unidades Acadêmicas", "uni-csv-unidades-academicas-da-ufs.csv", COLS_UNIDADE, 96, 80))
    t.append(table_output("stg.ufs_unidade", CONN_DW, "stg", "ufs_unidade", 400, 80))
    h.append(("CSV Unidades Acadêmicas", "stg.ufs_unidade"))
    t.append(csv_input("CSV Componentes Curriculares", "com-csv-componentes-curriculares-da-ufs.csv", COLS_COMPONENTE, 96, 176))
    t.append(table_output("stg.ufs_componente", CONN_DW, "stg", "ufs_componente", 400, 176))
    h.append(("CSV Componentes Curriculares", "stg.ufs_componente"))
    t.append(csv_input("CSV Docentes", "doc-csv-docentes-da-ufs.csv", COLS_DOCENTE, 96, 272))
    t.append(table_output("stg.ufs_docente", CONN_DW, "stg", "ufs_docente", 400, 272))
    h.append(("CSV Docentes", "stg.ufs_docente"))
    t.append(table_output("stg.ufs_turma", CONN_DW, "stg", "ufs_turma", 400, 560))
    for i, ano in enumerate(ANOS):
        nome = f"CSV Turmas {ano}"
        t.append(csv_input(nome, f"tur-csv-turmas-de-{ano}.csv", COLS_TURMA, 96, 368 + i * 64,
                           com_arquivo_e_linha=True))
        h.append((nome, "stg.ufs_turma"))
    pipeline("p01_staging_csv_ufs", "Carrega os CSV de Unidades, Componentes, Docentes e Turmas (2020-2026) no staging.", t, h)

    # ---------------- 02: PostgreSQL (parte 1) -> staging
    t, h = [], []
    for i, (tabela, sql) in enumerate(SQL_PG.items()):
        origem = f"PG {tabela.replace('uni_', 'universidade.')}"
        t.append(table_input(origem, CONN_PG, sql, 96, 80 + i * 96))
        t.append(table_output(f"stg.{tabela}", CONN_DW, "stg", tabela, 400, 80 + i * 96))
        h.append((origem, f"stg.{tabela}"))
    pipeline("p02_staging_postgres", "Extrai departamentos, disciplinas, professores, semestres e turmas/leciona do PostgreSQL (parte 1).", t, h)

    # ---------------- 03: MongoDB (parte 2) -> staging
    t = [mongo_input("MongoDB turmas (métricas de notas)", CONN_MONGO, "turmas", MONGO_PIPELINE, MONGO_CAMPOS, 96, 96),
         table_output("stg.mongo_turma_metricas", CONN_DW, "stg", "mongo_turma_metricas", 400, 96)]
    pipeline("p03_staging_mongodb", "Calcula no MongoDB (parte 2) matriculados, média, aprovados e reprovados por turma.",
             t, [("MongoDB turmas (métricas de notas)", "stg.mongo_turma_metricas")])

    # ---------------- 04..07: dimensões
    dims = [
        ("p04_dim_departamento", "Departamentos / unidades", SQL_DIM_DEPARTAMENTO, "dim_departamento",
         ["cod_depto"], ["nome", "fonte"]),
        ("p05_dim_semestre", "Semestres (ano, período)", SQL_DIM_SEMESTRE, "dim_semestre",
         ["ano", "periodo"], []),
        ("p06_dim_disciplina", "Disciplinas de graduação", SQL_DIM_DISCIPLINA, "dim_disciplina",
         ["codigo"], ["nome", "cod_depto", "nome_depto", "cr_total", "fonte"]),
        ("p07_dim_professor", "Professores", SQL_DIM_PROFESSOR, "dim_professor",
         ["fonte", "chave_origem"], ["nome", "tipo_jornada", "formacao", "cod_depto_lotacao", "nome_depto_lotacao"]),
    ]
    for arq, desc, sql, tabela, chaves, upd in dims:
        origem = f"Integrar fontes ({desc})"
        destino = f"estrela.{tabela}"
        pipeline(arq, f"Preenche estrela.{tabela} a partir do staging.",
                 [table_input(origem, CONN_DW, sql, 96, 96),
                  table_output(destino, CONN_DW, "estrela", tabela, 448, 96)],
                 [(origem, destino)])

    # ---------------- 08: fato
    pipeline("p08_fato_turma", "Preenche estrela.fato_turma (turma x professor) com as chaves das dimensões.",
             [table_input("Turmas + lookup das dimensões", CONN_DW, SQL_FATO, 96, 96),
              table_output("estrela.fato_turma", CONN_DW, "estrela", "fato_turma", 448, 96)],
             [("Turmas + lookup das dimensões", "estrela.fato_turma")])

    # ---------------- workflow principal
    etapas = [("01 Staging CSV UFS", "p01_staging_csv_ufs"), ("02 Staging PostgreSQL", "p02_staging_postgres"),
              ("03 Staging MongoDB", "p03_staging_mongodb"), ("04 dim_departamento", "p04_dim_departamento"),
              ("05 dim_semestre", "p05_dim_semestre"), ("06 dim_disciplina", "p06_dim_disciplina"),
              ("07 dim_professor", "p07_dim_professor"), ("08 fato_turma", "p08_fato_turma")]
    acoes = [acao_start(48, 96), acao_sql("Limpar staging e esquema estrela", CONN_DW, SQL_LIMPAR_STAGING, 192, 96)]
    hops = [("Start", "Limpar staging e esquema estrela")]
    anterior = "Limpar staging e esquema estrela"
    for i, (nome, arq) in enumerate(etapas):
        x, y = (352 + (i % 4) * 160, 96 if i < 4 else 224)
        acoes.append(acao_pipeline(nome, arq, x, y))
        hops.append((anterior, nome))
        anterior = nome
    acoes.append(acao_sucesso(832, 352))
    hops.append((anterior, "Sucesso"))
    workflow("wf_carga_esquema_estrela", "Executa todo o ETL: staging das 3 fontes, dimensões e fato.", acoes, hops)

    workflow("wf_limpar_esquema_estrela", "Esvazia dimensões e fato (para demonstrar a carga do zero).",
             [acao_start(48, 96), acao_sql("Truncar esquema estrela", CONN_DW, SQL_LIMPAR_ESTRELA, 224, 96),
              acao_sucesso(400, 96)],
             [("Start", "Truncar esquema estrela"), ("Truncar esquema estrela", "Sucesso")])

    # ---------------- metadados (conexões) e projeto
    rdbms = HOP / "metadata" / "rdbms"
    rdbms.mkdir(parents=True, exist_ok=True)
    for nome, db in [(CONN_PG, "${PG_DB_UNIVERSIDADE}"), (CONN_DW, "${DW_DB}")]:
        (rdbms / f"{nome}.json").write_text(json.dumps({
            "rdbms": {"POSTGRESQL": {
                "databaseName": db, "pluginId": "POSTGRESQL", "accessType": 0,
                "hostname": "${PG_HOST}", "password": "${ETL_PASSWORD}", "port": "${PG_PORT}",
                "pluginName": "PostgreSQL",
                "attributes": {"SUPPORTS_TIMESTAMP_DATA_TYPE": "Y", "QUOTE_ALL_FIELDS": "N",
                               "SUPPORTS_BOOLEAN_DATA_TYPE": "Y", "FORCE_IDENTIFIERS_TO_LOWERCASE": "N",
                               "PRESERVE_RESERVED_WORD_CASE": "Y", "SQL_CONNECT": "",
                               "FORCE_IDENTIFIERS_TO_UPPERCASE": "N", "PREFERRED_SCHEMA_NAME": ""},
                "manualUrl": "", "username": "${ETL_USER}"}},
            "name": nome}, indent=2), encoding="utf-8")

    mongo = HOP / "metadata" / "mongodb-connection"
    mongo.mkdir(parents=True, exist_ok=True)
    (mongo / f"{CONN_MONGO}.json").write_text(json.dumps({
        "authenticationDatabaseName": "${MONGO_AUTH_DB}", "journaled": True, "appName": "",
        "dbName": "${MONGO_DB}", "authenticationUser": "${MONGO_USER}", "connectTimeoutMs": "",
        "writeConcern": "", "authenticationPassword": "${MONGO_PASSWORD}", "connectionType": "STANDARD",
        "usingAllReplicaSetMembers": False, "usingSslSocketFactory": False, "replicationTimeoutMs": "",
        "hostname": "${MONGO_HOST}", "port": "${MONGO_PORT}", "name": CONN_MONGO,
        "readPreference": "PRIMARY", "socketTimeoutMs": "", "readPrefTagSets": "",
        "authenticationMechanism": "SCRAM_SHA_256"}, indent=2), encoding="utf-8")

    # Versão do repositório: só valores de exemplo. Os valores reais são gravados
    # localmente por scripts/configurar_hop.py, que lê o .env.
    escrever_project_config({n: v for n, v, _ in VARIAVEIS})
    print("[OK] Projeto Hop gerado em", HOP)


# Variáveis usadas pelas conexões do Hop: (nome, valor de exemplo, descrição)
VARIAVEIS = [
    ("PG_HOST", "seu-banco.xxxxxxxx.us-east-1.rds.amazonaws.com", "Endpoint do RDS"),
    ("PG_PORT", "5432", ""),
    ("PG_DB_UNIVERSIDADE", "postgres", "Database com o schema universidade (parte 1)"),
    ("DW_DB", "dw_universidade", "Database do esquema estrela"),
    ("ETL_USER", "etl_hop", "Usuário criado para o ETL"),
    ("ETL_PASSWORD", "TROQUE_ESTA_SENHA", ""),
    ("MONGO_HOST", "IP_PUBLICO_DO_EC2", "MongoDB da parte 2"),
    ("MONGO_PORT", "27017", ""),
    ("MONGO_DB", "universidade_nosql", ""),
    ("MONGO_AUTH_DB", "admin", ""),
    ("MONGO_USER", "etl_hop", "Usuário com role read no universidade_nosql"),
    ("MONGO_PASSWORD", "TROQUE_ESTA_SENHA", ""),
]


def escrever_project_config(valores):
    (HOP / "project-config.json").write_text(json.dumps({
        "metadataBaseFolder": "${PROJECT_HOME}/metadata",
        "unitTestsBasePath": "${PROJECT_HOME}",
        "dataSetsCsvFolder": "${PROJECT_HOME}/datasets",
        "enforcingExecutionInHome": True,
        "config": {"variables": [{"name": n, "value": valores[n], "description": d}
                                 for n, _, d in VARIAVEIS]}},
        indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    gerar()
