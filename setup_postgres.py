"""Parte 1 - Cria o esquema 'universidade' no PostgreSQL (RDS) a partir do dump da disciplina."""
import re

from config import BASE_DIR, get_pg_connection

DUMP = BASE_DIR / "sql" / "universidade-dump-engdados.sql"

# Ajusta as sequências depois do dump, que insere os ids explicitamente.
# Sem isso, o próximo INSERT usando o DEFAULT (nextval) colidiria com id 1.
AJUSTE_SEQUENCIAS = """
SELECT setval('universidade.seq_turma', (SELECT COALESCE(MAX(id_turma), 0) + 1 FROM universidade.turma), false);
SELECT setval(pg_get_serial_sequence('universidade.curso', 'idcurso'),
              (SELECT COALESCE(MAX(idcurso), 0) + 1 FROM universidade.curso), false);
SELECT setval(pg_get_serial_sequence('universidade.vinculo', 'idvinculo'),
              (SELECT COALESCE(MAX(idvinculo), 0) + 1 FROM universidade.vinculo), false);
SELECT setval(pg_get_serial_sequence('universidade.sala', 'id_sala'),
              (SELECT COALESCE(MAX(id_sala), 0) + 1 FROM universidade.sala), false);
SELECT setval(pg_get_serial_sequence('universidade.horario', 'id_horario'),
              (SELECT COALESCE(MAX(id_horario), 0) + 1 FROM universidade.horario), false);
"""

# O DROP SCHEMA ... CASCADE do dump apaga as permissões. Se os usuários do professor
# e do ETL (parte 3) já existirem, as permissões são concedidas de novo.
REAPLICAR_PERMISSOES = """
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'professor') THEN
    GRANT USAGE ON SCHEMA universidade TO professor;
    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA universidade TO professor;
    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA universidade TO professor;
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'etl_hop') THEN
    GRANT USAGE ON SCHEMA universidade TO etl_hop;
    GRANT SELECT ON ALL TABLES IN SCHEMA universidade TO etl_hop;
  END IF;
END $$;
"""


def carregar_dump_sql():
    sql_script = DUMP.read_text(encoding="utf-8")
    # O dump começa com "DROP SCHEMA universidade CASCADE;", que falha num banco novo.
    sql_script = re.sub(r"DROP SCHEMA\s+universidade\s+CASCADE",
                        "DROP SCHEMA IF EXISTS universidade CASCADE", sql_script, count=1)

    conn = get_pg_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql_script)
            cur.execute(AJUSTE_SEQUENCIAS)
            cur.execute(REAPLICAR_PERMISSOES)
            cur.execute("""SELECT count(*) FROM information_schema.tables
                           WHERE table_schema = 'universidade'""")
            n_tabelas = cur.fetchone()[0]
        conn.commit()
        print(f"[OK] Esquema 'universidade' recriado com {n_tabelas} tabelas e dados iniciais.")
    except Exception as e:
        conn.rollback()
        print(f"[ERRO] Falha ao carregar o dump: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    carregar_dump_sql()
