"""Configuração de conexão com os bancos (PostgreSQL no RDS e MongoDB no EC2).

As credenciais ficam no arquivo .env (fora do git). Copie .env.example para .env
e preencha com os endpoints da sua conta AWS.
"""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

PG_CONFIG = {
    "host": os.getenv("PG_HOST", "localhost"),
    "port": int(os.getenv("PG_PORT", "5432")),
    "dbname": os.getenv("PG_DB", "postgres"),
    "user": os.getenv("PG_USER", "postgres"),
    "password": os.getenv("PG_PASSWORD", ""),
}

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB", "universidade_nosql")

_mongo_client = None


def get_pg_connection():
    """Retorna uma conexão nova com o PostgreSQL."""
    return psycopg.connect(**PG_CONFIG, connect_timeout=10)


def get_mongo_db():
    """Retorna o banco do MongoDB (o cliente é reaproveitado entre chamadas)."""
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=8000)
    return _mongo_client[MONGO_DB_NAME]
