"""Parte 1 - Menu do CRUD relacional (PostgreSQL / RDS).

Cada operação mostra, logo em seguida, o estado da tabela no banco (efeito da operação),
para facilitar a gravação do vídeo pedido pelo professor.
"""
import crud_postgres as crud
from crud_postgres import mostrar
from setup_postgres import carregar_dump_sql


def _lista(texto):
    """'a@x.com, b@y.com' -> ['a@x.com', 'b@y.com'] ; vazio -> None"""
    itens = [t.strip() for t in texto.split(",") if t.strip()]
    return itens or None


def _opcional(texto, conv=str):
    texto = texto.strip()
    return conv(texto) if texto else None


def _pausa(ativa):
    if ativa:
        input("\n   [Enter para continuar]")


# ------------------------------------------------------------------------------
# Demonstração automática: insert -> read -> update -> delete nas 4 tabelas
# ------------------------------------------------------------------------------
def demonstracao(pausar=True):
    cpf, mat = 99999999999, "P999"
    print("\n=== DEMONSTRAÇÃO DO CRUD RELACIONAL (usuario, professor, turma, leciona) ===")

    print("\n--- 1. INSERT ---")
    crud.insert_usuario(cpf, "Prof Teste Silva", "1985-06-15", ["teste@ufs.br"],
                        ["79999990000"], "profteste", "senha123")
    mostrar(*crud.read_usuarios(cpf), "usuario após INSERT")
    crud.insert_professor(mat, cpf, "DCOMP", "Doutorado", "2024-01-10", "DE", 7500.0)
    mostrar(*crud.read_professores(mat), "professor após INSERT")
    id_turma = crud.insert_turma("COMP0311", 99, 2019, 1)
    mostrar(*crud.read_turmas(id_turma), "turma após INSERT")
    crud.insert_leciona(id_turma, mat)
    mostrar(*crud.read_leciona(id_turma), "leciona após INSERT")
    _pausa(pausar)

    print("\n--- 2. READ ---")
    mostrar(*crud.read_professores(), "todos os professores")
    _pausa(pausar)

    print("\n--- 3. UPDATE ---")
    crud.update_usuario(cpf, "Prof Teste Silva Atualizado", ["novo@ufs.br"], ["79911112222"])
    mostrar(*crud.read_usuarios(cpf), "usuario após UPDATE")
    crud.update_professor(mat, "DMA", "Doutorado", "40h", 8200.0)
    mostrar(*crud.read_professores(mat), "professor após UPDATE")
    crud.update_turma(id_turma, 88, 2019, 1)
    mostrar(*crud.read_turmas(id_turma), "turma após UPDATE")
    crud.update_leciona(id_turma, mat, "P100")
    mostrar(*crud.read_leciona(id_turma), "leciona após UPDATE")
    _pausa(pausar)

    print("\n--- 4. DELETE ---")
    crud.delete_leciona(id_turma, "P100")
    mostrar(*crud.read_leciona(id_turma), "leciona após DELETE")
    crud.delete_turma(id_turma)
    mostrar(*crud.read_turmas(id_turma), "turma após DELETE")
    crud.delete_professor(mat)
    mostrar(*crud.read_professores(mat), "professor após DELETE")
    crud.delete_usuario(cpf)
    mostrar(*crud.read_usuarios(cpf), "usuario após DELETE")


# ------------------------------------------------------------------------------
# Menus interativos
# ------------------------------------------------------------------------------
def menu_usuario():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    if op == "1":
        cpf = int(input("CPF (só números): "))
        crud.insert_usuario(cpf, input("Nome: "),
                            _opcional(input("Data nascimento (AAAA-MM-DD): ")),
                            _lista(input("E-mails (separados por vírgula): ")),
                            _lista(input("Telefones (separados por vírgula): ")),
                            _opcional(input("Login: ")), _opcional(input("Senha: ")))
        mostrar(*crud.read_usuarios(cpf), "usuario no banco")
    elif op == "2":
        mostrar(*crud.read_usuarios(), "universidade.usuario")
    elif op == "3":
        cpf = int(input("CPF do usuário: "))
        mostrar(*crud.read_usuarios(cpf), "antes")
        crud.update_usuario(cpf, input("Novo nome: "),
                            _lista(input("Novos e-mails (vírgula): ")),
                            _lista(input("Novos telefones (vírgula): ")))
        mostrar(*crud.read_usuarios(cpf), "depois")
    elif op == "4":
        cpf = int(input("CPF do usuário a remover: "))
        crud.delete_usuario(cpf)
        mostrar(*crud.read_usuarios(cpf), "usuario no banco após DELETE")


def menu_professor():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    if op == "1":
        mat = input("Matrícula (ex: P901): ").strip()
        crud.insert_professor(mat, _opcional(input("CPF (deve existir em usuario): "), int),
                              _opcional(input("Departamento (DCOMP, DMA, DFI...): ")),
                              _opcional(input("Formação (Graduação/Especialização/Mestrado/Doutorado): ")),
                              _opcional(input("Data admissão (AAAA-MM-DD): ")),
                              _opcional(input("Jornada (20h/40h/DE): ")),
                              _opcional(input("Salário: "), float))
        mostrar(*crud.read_professores(mat), "professor no banco")
    elif op == "2":
        mostrar(*crud.read_professores(), "universidade.professor")
    elif op == "3":
        mat = input("Matrícula do professor: ").strip()
        mostrar(*crud.read_professores(mat), "antes")
        crud.update_professor(mat, _opcional(input("Departamento: ")),
                              _opcional(input("Formação: ")),
                              _opcional(input("Jornada (20h/40h/DE): ")),
                              _opcional(input("Salário: "), float))
        mostrar(*crud.read_professores(mat), "depois")
    elif op == "4":
        mat = input("Matrícula do professor a remover: ").strip()
        crud.delete_professor(mat)
        mostrar(*crud.read_professores(mat), "professor no banco após DELETE")


def menu_turma():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    if op == "1":
        tid = crud.insert_turma(input("Código disciplina (ex: COMP0311): ").strip(),
                                int(input("Número da turma: ")),
                                int(input("Ano (semestre deve existir, ex: 2019): ")),
                                int(input("Semestre (ex: 1): ")))
        if tid:
            mostrar(*crud.read_turmas(tid), "turma no banco")
    elif op == "2":
        mostrar(*crud.read_turmas(), "universidade.turma")
    elif op == "3":
        tid = int(input("id_turma: "))
        mostrar(*crud.read_turmas(tid), "antes")
        crud.update_turma(tid, int(input("Novo número: ")), int(input("Ano: ")),
                          int(input("Semestre: ")))
        mostrar(*crud.read_turmas(tid), "depois")
    elif op == "4":
        tid = int(input("id_turma a remover: "))
        crud.delete_turma(tid)
        mostrar(*crud.read_turmas(tid), "turma no banco após DELETE")


def menu_leciona():
    op = input("[1] Inserir  [2] Listar  [3] Trocar professor  [4] Remover : ").strip()
    if op == "1":
        tid = int(input("id_turma: "))
        crud.insert_leciona(tid, input("Matrícula professor: ").strip())
        mostrar(*crud.read_leciona(tid), "leciona da turma")
    elif op == "2":
        mostrar(*crud.read_leciona(), "universidade.leciona")
    elif op == "3":
        tid = int(input("id_turma: "))
        mostrar(*crud.read_leciona(tid), "antes")
        crud.update_leciona(tid, input("Professor atual: ").strip(),
                            input("Novo professor: ").strip())
        mostrar(*crud.read_leciona(tid), "depois")
    elif op == "4":
        tid = int(input("id_turma: "))
        crud.delete_leciona(tid, input("Matrícula professor: ").strip())
        mostrar(*crud.read_leciona(tid), "leciona da turma após DELETE")


def menu():
    acoes = {"1": menu_usuario, "2": menu_professor, "3": menu_turma, "4": menu_leciona}
    while True:
        print("\n============ PARTE 1 - CRUD RELACIONAL (PostgreSQL / AWS RDS) ============")
        print("0. (Re)criar esquema 'universidade' com o dump da disciplina")
        print("1. USUARIO      2. PROFESSOR      3. TURMA      4. LECIONA")
        print("D. Demonstração automática (INSERT -> READ -> UPDATE -> DELETE)")
        print("S. Sair")
        op = input("Opção: ").strip().upper()
        try:
            if op == "0":
                carregar_dump_sql()
            elif op in acoes:
                acoes[op]()
            elif op == "D":
                demonstracao()
            elif op == "S":
                break
            else:
                print("Opção inválida.")
        except ValueError as e:
            print(f"[ERRO] Valor inválido: {e}")


if __name__ == "__main__":
    menu()
