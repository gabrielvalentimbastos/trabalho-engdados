-- Usuário de acesso do professor (exigido na Atividade 2: usuário professor / senha professor).
-- Executar no RDS como usuário master, no database "postgres", DEPOIS de criar o schema universidade
-- (python main_postgres.py -> opção 0).

CREATE ROLE professor LOGIN PASSWORD 'professor';

GRANT CONNECT ON DATABASE postgres TO professor;
GRANT USAGE ON SCHEMA universidade TO professor;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA universidade TO professor;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA universidade TO professor;
