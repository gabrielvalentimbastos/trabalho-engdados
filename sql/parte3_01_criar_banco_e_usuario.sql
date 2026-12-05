-- =============================================================================
-- PARTE 3 - Passo 1: criar o database do esquema estrela e o usuário de ETL.
-- Executar conectado ao RDS como usuário master, no database "postgres".
-- Troque a senha abaixo antes de executar.
-- =============================================================================

CREATE DATABASE dw_universidade;

CREATE ROLE etl_hop LOGIN PASSWORD 'TROQUE_ESTA_SENHA';

-- O usuário de ETL também LÊ a fonte relacional da parte 1 (database postgres, schema universidade)
GRANT CONNECT ON DATABASE postgres TO etl_hop;
GRANT USAGE ON SCHEMA universidade TO etl_hop;
GRANT SELECT ON ALL TABLES IN SCHEMA universidade TO etl_hop;
ALTER DEFAULT PRIVILEGES IN SCHEMA universidade GRANT SELECT ON TABLES TO etl_hop;
