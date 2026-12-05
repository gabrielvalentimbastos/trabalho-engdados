# Guia AWS: subir o PostgreSQL (RDS) e o MongoDB (EC2)

> Em conta AWS Academy / Learner Lab os recursos param quando a sessão do lab termina.
> Ligue o lab (e confira se o RDS e o EC2 estão *running*) antes de gravar os vídeos e antes da apresentação.

## 1. PostgreSQL no RDS (partes 1 e 3)

1. Abra **RDS → Create database**.
   - Engine: PostgreSQL. Template: *Free tier*. Instância `db.t3.micro` / `db.t4g.micro`.
   - *DB instance identifier*: `universidade-rds`. *Master username*: `postgres`. Escolha uma senha.
   - *Connectivity*: **Public access = Yes**. *VPC security group*: criar um novo, `rds-universidade`.
2. No **security group** `rds-universidade`, crie uma regra de entrada: *PostgreSQL (5432)*,
   origem **My IP**. No dia da apresentação, adicione também o IP do laboratório
   (ou `0.0.0.0/0` só durante a apresentação).
3. Copie o **Endpoint** (ex.: `universidade-rds.abc123.us-east-1.rds.amazonaws.com`) para o `.env`:
   ```
   PG_HOST=<endpoint>
   PG_USER=postgres
   PG_PASSWORD=<senha master>
   ```
4. Crie o schema da disciplina: `python main_postgres.py`, opção **0**.
5. No pgAdmin, conectado como `postgres`, rode `sql/00_usuario_professor.sql`. Ele cria
   o usuário `professor` / `professor` pedido na Atividade 2.

### Parte 3: database do esquema estrela + usuário de ETL
Use qualquer cliente (pgAdmin, DBeaver ou `psql`) conectado como `postgres`:
1. No database `postgres`, rode `sql/parte3_01_criar_banco_e_usuario.sql` (troque a senha do `etl_hop`).
2. Conecte no database `dw_universidade` e rode `sql/parte3_02_esquema_estrela.sql`.

## 2. MongoDB no EC2 (parte 2)

1. Abra **EC2 → Launch instance**.
   - AMI: **Ubuntu Server 24.04 LTS**. Tipo: `t3.small` (o `t2.micro`/`t3.micro` também roda, com 1 GB de RAM).
   - *Key pair*: crie e baixe o `.pem`.
   - *Security group* novo, `mongo-universidade`, com as regras de entrada *SSH (22)* de My IP e
     *Custom TCP 27017* de My IP (e do IP do laboratório no dia).
2. Conecte por SSH (`ssh -i chave.pem ubuntu@<IP público>`) ou pelo **EC2 Instance Connect**.
   Depois instale o MongoDB 8 (repositório oficial):
   ```bash
   sudo apt-get update && sudo apt-get install -y gnupg curl
   curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | sudo gpg -o /usr/share/keyrings/mongodb-server-8.0.gpg --dearmor
   echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu noble/mongodb-org/8.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-8.0.list
   sudo apt-get update && sudo apt-get install -y mongodb-org
   sudo systemctl enable --now mongod
   ```
3. Crie os usuários (troque as senhas):
   ```bash
   mongosh --eval '
     db.getSiblingDB("admin").createUser({user: "admin", pwd: "SENHA_ADMIN", roles: ["root"]});
     db.getSiblingDB("admin").createUser({user: "professor", pwd: "professor",
       roles: [{role: "readWrite", db: "universidade_nosql"}]});
     db.getSiblingDB("admin").createUser({user: "etl_hop", pwd: "SENHA_ETL",
       roles: [{role: "read", db: "universidade_nosql"}]});'
   ```
4. Libere o acesso externo com autenticação:
   ```bash
   sudo sed -i 's/bindIp: 127.0.0.1/bindIp: 0.0.0.0/' /etc/mongod.conf
   printf "security:\n  authorization: enabled\n" | sudo tee -a /etc/mongod.conf
   sudo systemctl restart mongod
   ```
5. No `.env`:
   ```
   MONGO_URI=mongodb://admin:SENHA_ADMIN@<IP público do EC2>:27017/admin
   ```
6. Crie as coleções e migre os dados: `python main_mongodb.py`, opção **0**.

> O IP público do EC2 muda quando a instância é parada e ligada de novo. Para fixá-lo,
> associe um **Elastic IP**, ou atualize o `.env` e o ambiente do Hop a cada vez.
