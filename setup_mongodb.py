"""Parte 2 - Cria as 11 coleções do MongoDB (com validação $jsonSchema e índices)
e migra os dados das 16 tabelas do esquema 'universidade' do PostgreSQL.

Mapeamento (detalhado em docs/relatorio_parte2_mapeamento_mongodb.md):
  usuario                               -> usuarios
  professor                             -> professores
  departamento                          -> departamentos
  curso                                 -> cursos
  estudante + vinculo                   -> estudantes (vinculos embutidos)
  disciplina                            -> disciplinas
  semestre                              -> semestres
  sala                                  -> salas
  horario                               -> horarios
  turma + leciona + alocacao + cursa    -> turmas (professores, alocacoes, matriculas embutidos)
  projeto + plano                       -> projetos (planos embutidos)
"""
import datetime as dt
from decimal import Decimal

from pymongo import ASCENDING

from config import get_mongo_db, get_pg_connection

# ------------------------------------------------------------------------------
# Tipos auxiliares para os validadores
# ------------------------------------------------------------------------------
NUM = ["double", "int", "long", "decimal"]


def _tipo(t, nulo=True, **extra):
    tipos = t if isinstance(t, list) else [t]
    return {"bsonType": tipos + (["null"] if nulo else []), **extra}


def _enum(valores, nulo=True):
    return {"enum": list(valores) + ([None] if nulo else [])}


MATRICULA = {"maxLength": 7}
CPF = ["long", "int"]

JORNADA = ["20h", "40h", "DE"]
FORMACAO = ["Graduação", "Especialização", "Mestrado", "Doutorado"]
GRAU = ["Bacharelado", "Licenciatura Plena"]
NIVEL = ["Graduação", "Mestrado", "Doutorado", "Lato"]
TURNO = ["Matutino", "Vespertino", "Noturno", "Turno Indefinido"]
STATUS = ["Ativo", "Cancelada", "Formando", "Graduado"]

SCHEMAS = {
    "usuarios": {
        "required": ["_id", "nome"],
        "properties": {
            "_id": _tipo(CPF, nulo=False),                       # cpf (PK)
            "nome": _tipo("string", nulo=False, maxLength=100),  # NOT NULL
            "data_nascimento": _tipo("date"),
            "email": _tipo("array", items={"bsonType": "string"}),
            "telefone": _tipo("array", items={"bsonType": "string"}),
            "login": _tipo("string", maxLength=45),               # UNIQUE (índice)
            "senha": _tipo("string", maxLength=32),
        },
    },
    "professores": {
        "required": ["_id"],
        "properties": {
            "_id": _tipo("string", nulo=False, **MATRICULA),     # mat_professor (PK)
            "cpf": _tipo(CPF),                                    # FK usuarios, UNIQUE
            "departamento": _tipo("string", maxLength=5),        # FK departamentos
            "formacao": _enum(FORMACAO),
            "data_admissao": _tipo("date"),
            "tipo_jornada_trabalho": _enum(JORNADA),
            "salario": _tipo(NUM),
        },
    },
    "departamentos": {
        "required": ["_id", "nome"],
        "properties": {
            "_id": _tipo("string", nulo=False, maxLength=5),     # cod_depto (PK)
            "nome": _tipo("string", nulo=False, maxLength=50),
            "chefe": _tipo("string", **MATRICULA),               # FK professores
            "orcamento": _tipo(NUM, minimum=0, exclusiveMinimum=True),         # CHECK orcamento > 0
            "comissal": _tipo(NUM),
        },
    },
    "cursos": {
        "required": ["_id", "nome", "turno"],
        "properties": {
            "_id": _tipo("int", nulo=False),                     # idCurso (PK)
            "nome": _tipo("string", nulo=False, maxLength=100),
            "grau": _enum(GRAU),
            "turno": _enum(TURNO, nulo=False),                   # NOT NULL
            "campus": _tipo("string", maxLength=100),
            "nivel": _enum(NIVEL),
        },
    },
    "estudantes": {
        "required": ["_id", "vinculos"],
        "properties": {
            "_id": _tipo("string", nulo=False, **MATRICULA),     # mat_estudante (PK)
            "cpf": _tipo(CPF),                                    # FK usuarios, UNIQUE
            "mc": _tipo(NUM, minimum=-99, maximum=99),           # DECIMAL(2)
            "ano_ingresso": _tipo("int"),
            "vinculos": {                                         # tabela vinculo embutida
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["id_vinculo"],
                    "properties": {
                        "id_vinculo": _tipo("int", nulo=False),   # idVinculo (PK, índice único)
                        "curso_id": _tipo("int"),                 # FK cursos (SET NULL)
                        "data_entrada": _tipo("date"),
                        "status": _enum(STATUS),
                        "data_saida": _tipo("date"),
                    },
                },
            },
        },
    },
    "disciplinas": {
        "required": ["_id", "nome"],
        "properties": {
            "_id": _tipo("string", nulo=False, maxLength=8),     # cod_disc (PK)
            "nome": _tipo("string", nulo=False, maxLength=40),
            "pre_req": _tipo("string", maxLength=8),             # FK disciplinas
            "creditos": _tipo("int", minimum=1, maximum=11),     # CHECK 1 <= creditos < 12
            "depto_responsavel": _tipo("string", maxLength=5),   # FK departamentos
        },
    },
    "semestres": {
        "required": ["_id"],
        "properties": {
            "_id": {                                              # PK composta (ano, semestre)
                "bsonType": "object",
                "required": ["ano", "semestre"],
                "properties": {"ano": _tipo("int", nulo=False),
                               "semestre": _tipo("int", nulo=False)},
            },
            "data_inicio": _tipo("date"),
            "data_fom": _tipo("date"),
        },
    },
    "salas": {
        "required": ["_id"],
        "properties": {
            "_id": _tipo("int", nulo=False),                     # id_sala (PK)
            "descricao": _tipo("string"),
        },
    },
    "horarios": {
        "required": ["_id", "dia", "slot"],
        "properties": {
            "_id": _tipo("int", nulo=False),                     # id_horario (PK)
            "dia": _tipo("string", nulo=False, maxLength=15),    # NOT NULL
            "slot": _tipo("int", nulo=False),                    # NOT NULL
        },
    },
    "turmas": {
        "required": ["_id", "cod_disc", "professores", "alocacoes", "matriculas"],
        "properties": {
            "_id": _tipo("int", nulo=False),                     # id_turma (PK)
            "cod_disc": _tipo("string", nulo=False, maxLength=8),  # NOT NULL, FK disciplinas
            "numero": _tipo("int"),
            "ano": _tipo("int"),                                  # FK semestres (ano, semestre)
            "semestre": _tipo("int"),
            "professores": {                                      # tabela leciona embutida
                "bsonType": "array",
                "items": {"bsonType": "string", **MATRICULA},
            },
            "alocacoes": {                                        # tabela alocacao embutida
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["id_horario"],
                    "properties": {"id_horario": _tipo("int", nulo=False),
                                   "id_sala": _tipo("int")},
                },
            },
            "matriculas": {                                       # tabela cursa embutida
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["mat_estudante"],
                    "properties": {"mat_estudante": _tipo("string", nulo=False, **MATRICULA),
                                   "nota": _tipo(NUM)},
                },
            },
        },
    },
    "projetos": {
        "required": ["_id", "planos"],
        "properties": {
            "_id": _tipo("int", nulo=False),                     # id_projeto (PK)
            "descricao": _tipo("string"),
            "planos": {                                           # tabela plano embutida
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["mat_estudante", "ano"],         # PK (mat_estudante, ano)
                    "properties": {"mat_professor": _tipo("string", **MATRICULA),
                                   "mat_estudante": _tipo("string", nulo=False, **MATRICULA),
                                   "ano": _tipo("int", nulo=False)},
                },
            },
        },
    },
}

# Índices: (coleção, campos, opções). Unicidade "parcial" = só vale quando o campo existe
# com valor, igual ao UNIQUE do PostgreSQL, que aceita vários NULL.
INDICES = [
    ("usuarios", [("login", ASCENDING)],
     dict(unique=True, partialFilterExpression={"login": {"$type": "string"}}, name="uq_login")),
    ("professores", [("cpf", ASCENDING)],
     dict(unique=True, partialFilterExpression={"cpf": {"$type": "number"}}, name="uq_prof_cpf")),
    ("professores", [("departamento", ASCENDING)], dict(name="ix_prof_depto")),
    ("estudantes", [("cpf", ASCENDING)],
     dict(unique=True, partialFilterExpression={"cpf": {"$type": "number"}}, name="uq_est_cpf")),
    ("estudantes", [("vinculos.id_vinculo", ASCENDING)],
     dict(unique=True, partialFilterExpression={"vinculos.id_vinculo": {"$exists": True}},
          name="uq_id_vinculo")),
    ("estudantes", [("vinculos.curso_id", ASCENDING)], dict(name="ix_vinculo_curso")),
    ("cursos", [("nome", ASCENDING), ("turno", ASCENDING), ("campus", ASCENDING), ("nivel", ASCENDING)],
     dict(unique=True, name="uq_curso")),
    ("turmas", [("cod_disc", ASCENDING), ("numero", ASCENDING), ("semestre", ASCENDING), ("ano", ASCENDING)],
     dict(unique=True, name="uq_turma")),
    ("turmas", [("alocacoes.id_horario", ASCENDING), ("alocacoes.id_sala", ASCENDING)],
     dict(unique=True, partialFilterExpression={"alocacoes.id_horario": {"$exists": True}},
          name="uq_alocacao")),
    ("turmas", [("matriculas.mat_estudante", ASCENDING)], dict(name="ix_cursa_estudante")),
    ("turmas", [("professores", ASCENDING)], dict(name="ix_leciona_professor")),
    ("projetos", [("planos.mat_estudante", ASCENDING), ("planos.ano", ASCENDING)],
     dict(unique=True, partialFilterExpression={"planos.mat_estudante": {"$exists": True}},
          name="pk_plano")),
]


def criar_colecoes_com_restricoes(db):
    for nome in db.list_collection_names():
        db.drop_collection(nome)
    for nome, schema in SCHEMAS.items():
        db.create_collection(nome, validator={"$jsonSchema": {"bsonType": "object", **schema}},
                             validationLevel="strict", validationAction="error")
    for colecao, campos, opcoes in INDICES:
        db[colecao].create_index(campos, **opcoes)
    print(f"[OK] {len(SCHEMAS)} coleções criadas com $jsonSchema e {len(INDICES)} índices.")


# ------------------------------------------------------------------------------
# Conversões PostgreSQL -> BSON
# ------------------------------------------------------------------------------
def _data(v):
    """date do PostgreSQL -> datetime (o BSON só tem o tipo date com hora)."""
    return dt.datetime.combine(v, dt.time()) if isinstance(v, dt.date) else None


def _num(v):
    return float(v) if isinstance(v, (Decimal, float)) else v


def _int(v):
    return int(v) if v is not None else None


def migrar_dados_postgres_para_mongo():
    pg = get_pg_connection()
    db = get_mongo_db()
    criar_colecoes_com_restricoes(db)

    def q(sql):
        with pg.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    try:
        docs = {}
        docs["usuarios"] = [
            {"_id": int(cpf), "nome": nome, "data_nascimento": _data(nasc), "email": email,
             "telefone": tel, "login": login, "senha": senha}
            for cpf, nome, nasc, email, tel, login, senha in q(
                "SELECT cpf, nome, data_nascimento, email, telefone, login, senha FROM universidade.usuario")]

        docs["departamentos"] = [
            {"_id": cod, "nome": nome, "chefe": chefe, "orcamento": _num(orc), "comissal": _num(com)}
            for cod, nome, chefe, orc, com in q(
                "SELECT cod_depto, nome, chefe, orcamento, comissal FROM universidade.departamento")]

        docs["professores"] = [
            {"_id": mat, "cpf": _int(cpf), "departamento": depto, "formacao": form,
             "data_admissao": _data(adm), "tipo_jornada_trabalho": jor, "salario": _num(sal)}
            for mat, cpf, depto, form, adm, jor, sal in q(
                """SELECT mat_professor, cpf, departamento, formacao::text, data_admissao,
                          tipo_jornada_trabalho::text, salario FROM universidade.professor""")]

        docs["cursos"] = [
            {"_id": i, "nome": nome, "grau": grau, "turno": turno, "campus": campus, "nivel": nivel}
            for i, nome, grau, turno, campus, nivel in q(
                """SELECT idcurso, nome, grau::text, turno::text, campus, nivel::text
                   FROM universidade.curso""")]

        vinculos = q("""SELECT idvinculo, mat_estudante, curso, data_entrada, status::text, data_saida
                        FROM universidade.vinculo ORDER BY idvinculo""")
        docs["estudantes"] = [
            {"_id": mat, "cpf": _int(cpf), "mc": _num(mc), "ano_ingresso": ano,
             "vinculos": [{"id_vinculo": v[0], "curso_id": v[2], "data_entrada": _data(v[3]),
                           "status": v[4], "data_saida": _data(v[5])}
                          for v in vinculos if v[1] == mat]}
            for mat, cpf, mc, ano in q(
                "SELECT mat_estudante, cpf, mc, ano_ingresso FROM universidade.estudante")]
        orfaos = [v for v in vinculos if v[1] is None]
        if orfaos:
            print(f"[AVISO] {len(orfaos)} vínculo(s) sem estudante (mat NULL) não migrados.")

        docs["disciplinas"] = [
            {"_id": cod, "nome": nome, "pre_req": pre, "creditos": cr, "depto_responsavel": dep}
            for cod, nome, pre, cr, dep in q(
                "SELECT cod_disc, nome, pre_req, creditos, depto_responsavel FROM universidade.disciplina")]

        docs["semestres"] = [
            {"_id": {"ano": ano, "semestre": sem}, "data_inicio": _data(ini), "data_fom": _data(fim)}
            for ano, sem, ini, fim in q(
                "SELECT ano, semestre, data_inicio, data_fom FROM universidade.semestre")]

        docs["salas"] = [{"_id": i, "descricao": d}
                         for i, d in q("SELECT id_sala, descricao FROM universidade.sala")]
        docs["horarios"] = [{"_id": i, "dia": d, "slot": s}
                            for i, d, s in q("SELECT id_horario, dia, slot FROM universidade.horario")]

        planos = q("SELECT id_projeto, mat_professor, mat_estudante, ano FROM universidade.plano")
        docs["projetos"] = [
            {"_id": pid, "descricao": desc,
             "planos": [{"mat_professor": p[1], "mat_estudante": p[2], "ano": p[3]}
                        for p in planos if p[0] == pid]}
            for pid, desc in q("SELECT id_projeto, descricao FROM universidade.projeto")]

        leciona = q("SELECT id_turma, mat_professor FROM universidade.leciona ORDER BY mat_professor")
        alocacao = q("SELECT id_turma, id_horario, id_sala FROM universidade.alocacao")
        cursa = q("SELECT id_turma, mat_estudante, nota FROM universidade.cursa ORDER BY mat_estudante")
        docs["turmas"] = [
            {"_id": tid, "cod_disc": cod, "numero": num, "ano": ano, "semestre": sem,
             "professores": [l[1] for l in leciona if l[0] == tid],
             "alocacoes": [{"id_horario": a[1], "id_sala": a[2]} for a in alocacao if a[0] == tid],
             "matriculas": [{"mat_estudante": c[1], "nota": _num(c[2])} for c in cursa if c[0] == tid]}
            for tid, cod, num, ano, sem in q(
                "SELECT id_turma, cod_disc, numero, ano, semestre FROM universidade.turma ORDER BY id_turma")]

        for colecao, lista in docs.items():
            if lista:
                db[colecao].insert_many(lista)

        print("[OK] Migração das 16 tabelas concluída. Documentos por coleção:")
        for colecao in SCHEMAS:
            print(f"     {colecao:<14} {db[colecao].count_documents({})}")
    finally:
        pg.close()


if __name__ == "__main__":
    migrar_dados_postgres_para_mongo()
