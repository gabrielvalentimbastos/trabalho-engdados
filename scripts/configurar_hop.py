"""Preenche hop/project-config.json com os endpoints e senhas reais, lidos do .env.

O arquivo do repositório tem só valores de exemplo. Este script grava os valores reais
localmente e pede ao git para ignorar essa alteração (skip-worktree), para que as
credenciais não sejam enviadas ao GitHub.

    python scripts/configurar_hop.py

Depois, feche e abra o Hop de novo. Rode outra vez sempre que o IP do EC2 mudar.
"""
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import config  # noqa: E402  (carrega o .env)
import gerar_hop  # noqa: E402

faltando = [v for v in ("PG_HOST", "MONGO_URI", "ETL_PASSWORD") if not os.getenv(v)]
if faltando:
    sys.exit(f"[ERRO] Preencha no .env: {', '.join(faltando)}")

valores = {n: v for n, v, _ in gerar_hop.VARIAVEIS}
valores.update({
    "PG_HOST": config.PG_CONFIG["host"],
    "PG_PORT": str(config.PG_CONFIG["port"]),
    "PG_DB_UNIVERSIDADE": config.PG_CONFIG["dbname"],
    "ETL_PASSWORD": os.environ["ETL_PASSWORD"],
    "MONGO_HOST": urlparse(config.MONGO_URI).hostname,
    "MONGO_PORT": str(urlparse(config.MONGO_URI).port or 27017),
    "MONGO_DB": config.MONGO_DB_NAME,
    "MONGO_PASSWORD": os.getenv("MONGO_ETL_PASSWORD", os.environ["ETL_PASSWORD"]),
})
gerar_hop.escrever_project_config(valores)
subprocess.run(["git", "update-index", "--skip-worktree", "hop/project-config.json"],
               cwd=REPO, check=False)
print(f"[OK] hop/project-config.json configurado (RDS {valores['PG_HOST'][:20]}..., "
      f"MongoDB {valores['MONGO_HOST']}). Reabra o Hop.")
