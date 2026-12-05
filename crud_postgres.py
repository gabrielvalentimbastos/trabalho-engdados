"""Parte 1 - CRUD relacional (PostgreSQL) das tabelas usuario, professor, turma e leciona."""
from config import get_pg_connection


def _executar(sql, params=(), descricao="", retorna_linha=False):
    """Executa um comando de escrita numa transação própria e informa o resultado."""
    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            linha = cur.fetchone() if retorna_linha else None
            afetadas = cur.rowcount
        conn.commit()
        if afetadas == 0:
            print(f"[AVISO] {descricao}: nenhum registro encontrado.")
        else:
            print(f"[OK] {descricao} ({afetadas} linha(s) afetada(s)).")
        return linha
    except Exception as e:
        conn.rollback()
        print(f"[ERRO] {descricao}: {e}")
        return None
    finally:
        conn.close()


def _consultar(sql, params=()):
    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            colunas = [c.name for c in cur.description]
            return colunas, cur.fetchall()
    finally:
        conn.close()


def mostrar(colunas, linhas, titulo=""):
    """Imprime o resultado de uma consulta como tabela, para mostrar o efeito no banco."""
    if titulo:
        print(f"\n>> {titulo}")
    if not linhas:
        print("   (nenhuma linha)")
        return
    texto = [[("" if v is None else str(v)) for v in l] for l in linhas]
    larg = [max(len(c), *(len(l[i]) for l in texto)) for i, c in enumerate(colunas)]
    print("   " + " | ".join(c.ljust(larg[i]) for i, c in enumerate(colunas)))
    print("   " + "-+-".join("-" * w for w in larg))
    for l in texto:
        print("   " + " | ".join(v.ljust(larg[i]) for i, v in enumerate(l)))


# ==============================================================================
# USUARIO
# ==============================================================================
def insert_usuario(cpf, nome, data_nasc, emails, telefones, login, senha):
    return _executar(
        """INSERT INTO universidade.usuario
           (cpf, nome, data_nascimento, email, telefone, login, senha)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (cpf, nome, data_nasc, emails, telefones, login, senha),
        f"INSERT usuario CPF {cpf}")


def read_usuarios(cpf=None):
    sql = """SELECT cpf, nome, data_nascimento, email, telefone, login
             FROM universidade.usuario"""
    if cpf is not None:
        return _consultar(sql + " WHERE cpf = %s", (cpf,))
    return _consultar(sql + " ORDER BY cpf")


def update_usuario(cpf, novo_nome, novos_emails, novos_telefones):
    return _executar(
        """UPDATE universidade.usuario SET nome = %s, email = %s, telefone = %s
           WHERE cpf = %s""",
        (novo_nome, novos_emails, novos_telefones, cpf),
        f"UPDATE usuario CPF {cpf}")


def delete_usuario(cpf):
    # FK em professor/estudante é ON DELETE SET NULL: o cpf deles vira NULL.
    return _executar("DELETE FROM universidade.usuario WHERE cpf = %s", (cpf,),
                     f"DELETE usuario CPF {cpf}")


# ==============================================================================
# PROFESSOR
# ==============================================================================
def insert_professor(mat_professor, cpf, departamento, formacao, data_admissao, jornada, salario):
    return _executar(
        """INSERT INTO universidade.professor
           (mat_professor, cpf, departamento, formacao, data_admissao,
            tipo_jornada_trabalho, salario)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (mat_professor, cpf, departamento, formacao, data_admissao, jornada, salario),
        f"INSERT professor {mat_professor}")


def read_professores(mat_professor=None):
    sql = """SELECT p.mat_professor, u.nome, p.cpf, p.departamento, p.formacao,
                    p.data_admissao, p.tipo_jornada_trabalho, p.salario
             FROM universidade.professor p
             LEFT JOIN universidade.usuario u ON p.cpf = u.cpf"""
    if mat_professor is not None:
        return _consultar(sql + " WHERE p.mat_professor = %s", (mat_professor,))
    return _consultar(sql + " ORDER BY length(p.mat_professor), p.mat_professor")


def update_professor(mat_professor, departamento, formacao, jornada, salario):
    return _executar(
        """UPDATE universidade.professor
           SET departamento = %s, formacao = %s, tipo_jornada_trabalho = %s, salario = %s
           WHERE mat_professor = %s""",
        (departamento, formacao, jornada, salario, mat_professor),
        f"UPDATE professor {mat_professor}")


def delete_professor(mat_professor):
    # leciona: ON DELETE CASCADE / departamento.chefe e plano: ON DELETE SET NULL.
    return _executar("DELETE FROM universidade.professor WHERE mat_professor = %s",
                     (mat_professor,), f"DELETE professor {mat_professor}")


# ==============================================================================
# TURMA
# ==============================================================================
def insert_turma(cod_disc, numero, ano, semestre):
    """Insere usando a sequência seq_turma (DEFAULT de id_turma) e devolve o id gerado."""
    linha = _executar(
        """INSERT INTO universidade.turma (cod_disc, numero, ano, semestre)
           VALUES (%s, %s, %s, %s) RETURNING id_turma""",
        (cod_disc, numero, ano, semestre),
        f"INSERT turma {cod_disc} T{numero} {ano}/{semestre}", retorna_linha=True)
    return linha[0] if linha else None


def read_turmas(id_turma=None):
    sql = """SELECT t.id_turma, t.cod_disc, d.nome AS disciplina, t.numero, t.ano, t.semestre
             FROM universidade.turma t
             JOIN universidade.disciplina d ON t.cod_disc = d.cod_disc"""
    if id_turma is not None:
        return _consultar(sql + " WHERE t.id_turma = %s", (id_turma,))
    return _consultar(sql + " ORDER BY t.id_turma")


def update_turma(id_turma, novo_numero, novo_ano, novo_semestre):
    return _executar(
        """UPDATE universidade.turma SET numero = %s, ano = %s, semestre = %s
           WHERE id_turma = %s""",
        (novo_numero, novo_ano, novo_semestre, id_turma),
        f"UPDATE turma {id_turma}")


def delete_turma(id_turma):
    # leciona e cursa: ON DELETE CASCADE.
    return _executar("DELETE FROM universidade.turma WHERE id_turma = %s", (id_turma,),
                     f"DELETE turma {id_turma}")


# ==============================================================================
# LECIONA
# ==============================================================================
def insert_leciona(id_turma, mat_professor):
    return _executar(
        "INSERT INTO universidade.leciona (id_turma, mat_professor) VALUES (%s, %s)",
        (id_turma, mat_professor), f"INSERT leciona turma {id_turma} -> {mat_professor}")


def read_leciona(id_turma=None):
    sql = """SELECT l.id_turma, t.cod_disc, t.ano, t.semestre, l.mat_professor, u.nome AS professor
             FROM universidade.leciona l
             JOIN universidade.turma t ON l.id_turma = t.id_turma
             JOIN universidade.professor p ON l.mat_professor = p.mat_professor
             LEFT JOIN universidade.usuario u ON p.cpf = u.cpf"""
    if id_turma is not None:
        return _consultar(sql + " WHERE l.id_turma = %s", (id_turma,))
    return _consultar(sql + " ORDER BY l.id_turma, l.mat_professor")


def update_leciona(id_turma, mat_professor_atual, mat_professor_novo):
    return _executar(
        """UPDATE universidade.leciona SET mat_professor = %s
           WHERE id_turma = %s AND mat_professor = %s""",
        (mat_professor_novo, id_turma, mat_professor_atual),
        f"UPDATE leciona turma {id_turma}: {mat_professor_atual} -> {mat_professor_novo}")


def delete_leciona(id_turma, mat_professor):
    return _executar(
        "DELETE FROM universidade.leciona WHERE id_turma = %s AND mat_professor = %s",
        (id_turma, mat_professor), f"DELETE leciona turma {id_turma} / {mat_professor}")
