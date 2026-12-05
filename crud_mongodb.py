"""Parte 2 - CRUD no MongoDB das estruturas usuario, estudante, vinculo e curso.

Restrições garantidas:
  - chave / unique / not null / domínio: validador $jsonSchema + índices únicos (setup_mongodb.py)
  - integridade referencial: verificada aqui, na aplicação, reproduzindo as ações
    ON DELETE / ON UPDATE do esquema relacional.
"""
import datetime as dt

from pymongo.errors import DuplicateKeyError, WriteError

from config import get_mongo_db


def _data(texto):
    """'AAAA-MM-DD' -> datetime (tipo date do BSON). Vazio/None -> None."""
    if not texto:
        return None
    if isinstance(texto, dt.datetime):
        return texto
    return dt.datetime.strptime(str(texto), "%Y-%m-%d")


def _erro(descricao, e):
    if isinstance(e, DuplicateKeyError):
        print(f"[ERRO] {descricao}: chave duplicada (PK/UNIQUE) -> {e.details.get('keyValue')}")
    elif isinstance(e, WriteError) and e.code == 121:
        print(f"[ERRO] {descricao}: documento rejeitado pelo $jsonSchema (tipo, domínio ou NOT NULL).")
    else:
        print(f"[ERRO] {descricao}: {e}")


def _fmt(v):
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, dict):
        return {k: _fmt(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_fmt(x) for x in v]
    return v


def mostrar(docs, titulo=""):
    """Imprime documentos de forma legível, para mostrar o efeito no banco."""
    if titulo:
        print(f"\n>> {titulo}")
    if not docs:
        print("   (nenhum documento)")
    for d in docs:
        print("  ", _fmt(d))


# ==============================================================================
# USUARIOS
# ==============================================================================
def insert_usuario(cpf, nome, data_nasc, emails, telefones, login, senha):
    try:
        get_mongo_db().usuarios.insert_one({
            "_id": int(cpf), "nome": nome, "data_nascimento": _data(data_nasc),
            "email": emails, "telefone": telefones, "login": login, "senha": senha})
        print(f"[OK] INSERT usuarios CPF {cpf}.")
    except Exception as e:
        _erro("INSERT usuarios", e)


def read_usuarios(cpf=None):
    filtro = {} if cpf is None else {"_id": int(cpf)}
    return list(get_mongo_db().usuarios.find(filtro, {"senha": 0}).sort("_id", 1))


def update_usuario(cpf, novo_nome, novos_emails, novos_telefones):
    try:
        res = get_mongo_db().usuarios.update_one(
            {"_id": int(cpf)},
            {"$set": {"nome": novo_nome, "email": novos_emails, "telefone": novos_telefones}})
        print(f"[OK] UPDATE usuarios CPF {cpf}." if res.matched_count
              else f"[AVISO] Usuário CPF {cpf} não encontrado.")
    except Exception as e:
        _erro("UPDATE usuarios", e)


def delete_usuario(cpf):
    db = get_mongo_db()
    cpf = int(cpf)
    # FK estudante.cpf e professor.cpf -> usuario: ON DELETE SET NULL
    e = db.estudantes.update_many({"cpf": cpf}, {"$set": {"cpf": None}}).modified_count
    p = db.professores.update_many({"cpf": cpf}, {"$set": {"cpf": None}}).modified_count
    res = db.usuarios.delete_one({"_id": cpf})
    if res.deleted_count:
        print(f"[OK] DELETE usuarios CPF {cpf} (SET NULL em {e} estudante(s), {p} professor(es)).")
    else:
        print(f"[AVISO] Usuário CPF {cpf} não encontrado.")


# ==============================================================================
# CURSOS
# ==============================================================================
def insert_curso(nome, grau, turno, campus, nivel, id_curso=None):
    """idCurso é SERIAL no PostgreSQL: se não for informado, usa o próximo número."""
    db = get_mongo_db()
    if id_curso is None:
        ultimo = db.cursos.find_one(sort=[("_id", -1)])
        id_curso = (ultimo["_id"] + 1) if ultimo else 1
    try:
        db.cursos.insert_one({"_id": int(id_curso), "nome": nome, "grau": grau,
                              "turno": turno, "campus": campus, "nivel": nivel})
        print(f"[OK] INSERT cursos id {id_curso}.")
        return int(id_curso)
    except Exception as e:
        _erro("INSERT cursos", e)
        return None


def read_cursos(id_curso=None):
    filtro = {} if id_curso is None else {"_id": int(id_curso)}
    return list(get_mongo_db().cursos.find(filtro).sort("_id", 1))


def update_curso(id_curso, nome, grau, turno, campus, nivel):
    try:
        res = get_mongo_db().cursos.update_one(
            {"_id": int(id_curso)},
            {"$set": {"nome": nome, "grau": grau, "turno": turno, "campus": campus, "nivel": nivel}})
        print(f"[OK] UPDATE cursos id {id_curso}." if res.matched_count
              else f"[AVISO] Curso {id_curso} não encontrado.")
    except Exception as e:
        _erro("UPDATE cursos", e)


def delete_curso(id_curso):
    db = get_mongo_db()
    id_curso = int(id_curso)
    if not db.cursos.find_one({"_id": id_curso}):
        print(f"[AVISO] Curso {id_curso} não encontrado.")
        return
    # FK vinculo.curso -> curso: ON DELETE SET NULL (nos vínculos embutidos)
    afet = db.estudantes.update_many(
        {"vinculos.curso_id": id_curso},
        {"$set": {"vinculos.$[v].curso_id": None}},
        array_filters=[{"v.curso_id": id_curso}]).modified_count
    db.cursos.delete_one({"_id": id_curso})
    print(f"[OK] DELETE cursos id {id_curso} (SET NULL em vínculos de {afet} estudante(s)).")


# ==============================================================================
# ESTUDANTES
# ==============================================================================
def insert_estudante(mat_estudante, cpf, mc, ano_ingresso):
    db = get_mongo_db()
    if cpf is not None and not db.usuarios.find_one({"_id": int(cpf)}):
        print(f"[ERRO] Integridade referencial: CPF {cpf} não existe em 'usuarios'.")
        return
    try:
        db.estudantes.insert_one({
            "_id": mat_estudante, "cpf": int(cpf) if cpf is not None else None,
            "mc": float(mc) if mc is not None else None,
            "ano_ingresso": int(ano_ingresso) if ano_ingresso is not None else None,
            "vinculos": []})
        print(f"[OK] INSERT estudantes {mat_estudante}.")
    except Exception as e:
        _erro("INSERT estudantes", e)


def read_estudantes(mat_estudante=None):
    """Estudante + nome do usuário ($lookup = JOIN) + vínculos embutidos."""
    pipeline = [] if mat_estudante is None else [{"$match": {"_id": mat_estudante}}]
    pipeline += [
        {"$lookup": {"from": "usuarios", "localField": "cpf", "foreignField": "_id", "as": "u"}},
        {"$project": {"_id": 1, "nome": {"$first": "$u.nome"}, "cpf": 1, "mc": 1,
                      "ano_ingresso": 1, "vinculos": 1}},
        {"$sort": {"_id": 1}},
    ]
    return list(get_mongo_db().estudantes.aggregate(pipeline))


def update_estudante(mat_estudante, novo_mc, novo_ano_ingresso):
    try:
        res = get_mongo_db().estudantes.update_one(
            {"_id": mat_estudante},
            {"$set": {"mc": float(novo_mc) if novo_mc is not None else None,
                      "ano_ingresso": int(novo_ano_ingresso) if novo_ano_ingresso is not None else None}})
        print(f"[OK] UPDATE estudantes {mat_estudante}." if res.matched_count
              else f"[AVISO] Estudante {mat_estudante} não encontrado.")
    except Exception as e:
        _erro("UPDATE estudantes", e)


def delete_estudante(mat_estudante):
    db = get_mongo_db()
    if not db.estudantes.find_one({"_id": mat_estudante}):
        print(f"[AVISO] Estudante {mat_estudante} não encontrado.")
        return
    # plano: mat_estudante faz parte da PK, então o SET NULL do relacional falharia.
    # Reproduzimos o mesmo efeito: a exclusão é bloqueada.
    if db.projetos.find_one({"planos.mat_estudante": mat_estudante}):
        print(f"[ERRO] Integridade referencial: {mat_estudante} possui plano em 'projetos'. "
              "Remova o plano antes.")
        return
    # cursa -> estudante: ON DELETE CASCADE (matrículas embutidas nas turmas)
    t = db.turmas.update_many({"matriculas.mat_estudante": mat_estudante},
                              {"$pull": {"matriculas": {"mat_estudante": mat_estudante}}}).modified_count
    # vinculos estão embutidos: saem junto com o documento do estudante
    db.estudantes.delete_one({"_id": mat_estudante})
    print(f"[OK] DELETE estudantes {mat_estudante} (CASCADE em matrículas de {t} turma(s)).")


# ==============================================================================
# VINCULOS (embutidos em estudantes)
# ==============================================================================
def insert_vinculo(mat_estudante, curso_id, data_entrada, status, data_saida=None, id_vinculo=None):
    db = get_mongo_db()
    if not db.estudantes.find_one({"_id": mat_estudante}):
        print(f"[ERRO] Integridade referencial: estudante {mat_estudante} não existe.")
        return None
    if curso_id is not None and not db.cursos.find_one({"_id": int(curso_id)}):
        print(f"[ERRO] Integridade referencial: curso {curso_id} não existe.")
        return None
    if id_vinculo is None:  # idVinculo é SERIAL: próximo número livre
        maior = list(db.estudantes.aggregate([{"$unwind": "$vinculos"},
                                              {"$group": {"_id": None, "m": {"$max": "$vinculos.id_vinculo"}}}]))
        id_vinculo = (maior[0]["m"] + 1) if maior else 1
    try:
        db.estudantes.update_one(
            {"_id": mat_estudante},
            {"$push": {"vinculos": {"id_vinculo": int(id_vinculo),
                                    "curso_id": int(curso_id) if curso_id is not None else None,
                                    "data_entrada": _data(data_entrada), "status": status,
                                    "data_saida": _data(data_saida)}}})
        print(f"[OK] INSERT vínculo {id_vinculo} no estudante {mat_estudante}.")
        return int(id_vinculo)
    except Exception as e:
        _erro("INSERT vínculo", e)
        return None


def read_vinculos(mat_estudante=None):
    pipeline = [] if mat_estudante is None else [{"$match": {"_id": mat_estudante}}]
    pipeline += [
        {"$unwind": "$vinculos"},
        {"$lookup": {"from": "cursos", "localField": "vinculos.curso_id", "foreignField": "_id", "as": "c"}},
        {"$project": {"_id": 0, "id_vinculo": "$vinculos.id_vinculo", "mat_estudante": "$_id",
                      "curso_id": "$vinculos.curso_id", "curso": {"$first": "$c.nome"},
                      "status": "$vinculos.status", "data_entrada": "$vinculos.data_entrada",
                      "data_saida": "$vinculos.data_saida"}},
        {"$sort": {"id_vinculo": 1}},
    ]
    return list(get_mongo_db().estudantes.aggregate(pipeline))


def update_vinculo(mat_estudante, id_vinculo, curso_id, novo_status, data_saida=None):
    db = get_mongo_db()
    if curso_id is not None and not db.cursos.find_one({"_id": int(curso_id)}):
        print(f"[ERRO] Integridade referencial: curso {curso_id} não existe.")
        return
    try:
        res = db.estudantes.update_one(
            {"_id": mat_estudante, "vinculos.id_vinculo": int(id_vinculo)},
            {"$set": {"vinculos.$.curso_id": int(curso_id) if curso_id is not None else None,
                      "vinculos.$.status": novo_status,
                      "vinculos.$.data_saida": _data(data_saida)}})
        print(f"[OK] UPDATE vínculo {id_vinculo}." if res.matched_count
              else f"[AVISO] Vínculo {id_vinculo} de {mat_estudante} não encontrado.")
    except Exception as e:
        _erro("UPDATE vínculo", e)


def delete_vinculo(mat_estudante, id_vinculo):
    res = get_mongo_db().estudantes.update_one(
        {"_id": mat_estudante}, {"$pull": {"vinculos": {"id_vinculo": int(id_vinculo)}}})
    print(f"[OK] DELETE vínculo {id_vinculo} de {mat_estudante}." if res.modified_count
          else f"[AVISO] Vínculo {id_vinculo} de {mat_estudante} não encontrado.")
