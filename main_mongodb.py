"""Parte 2 - Menu do CRUD NoSQL (MongoDB / AWS EC2): usuarios, estudantes, vinculos e cursos.

Cada operação mostra, logo em seguida, o documento no banco (efeito da operação).
"""
import crud_mongodb as crud
from crud_mongodb import mostrar
from setup_mongodb import migrar_dados_postgres_para_mongo


def _lista(texto):
    itens = [t.strip() for t in texto.split(",") if t.strip()]
    return itens or None


def _opc(texto, conv=str):
    texto = texto.strip()
    return conv(texto) if texto else None


def _pausa(ativa):
    if ativa:
        input("\n   [Enter para continuar]")


def demonstracao(pausar=True):
    cpf, mat = 88888888888, "E999"
    print("\n=== DEMONSTRAÇÃO DO CRUD NOSQL (usuarios, estudantes, vinculos, cursos) ===")

    print("\n--- 1. INSERT ---")
    crud.insert_usuario(cpf, "Aluno Teste NoSQL", "2002-05-10", ["aluno.nosql@ufs.br"],
                        ["79988887777"], "alunonosql", "s123")
    mostrar(crud.read_usuarios(cpf), "usuarios após INSERT")
    id_curso = crud.insert_curso("Engenharia de Dados", "Bacharelado", "Noturno", "São Cristóvão", "Graduação")
    mostrar(crud.read_cursos(id_curso), "cursos após INSERT")
    crud.insert_estudante(mat, cpf, 8, 2025)
    id_vinc = crud.insert_vinculo(mat, id_curso, "2025-03-01", "Ativo")
    mostrar(crud.read_estudantes(mat), "estudantes (com vínculo embutido) após INSERT")

    print("\n--- Restrições sendo aplicadas ---")
    crud.insert_curso("Curso Inválido", "Bacharelado", "Madrugada", "Itabaiana", "Graduação")  # ENUM
    crud.insert_estudante("E998", 12345678900, 5, 2025)                                    # FK
    crud.insert_usuario(cpf, "Duplicado", None, None, None, None, None)                     # PK
    _pausa(pausar)

    print("\n--- 2. READ ---")
    mostrar(crud.read_vinculos(), "todos os vínculos")
    _pausa(pausar)

    print("\n--- 3. UPDATE ---")
    crud.update_usuario(cpf, "Aluno Teste NoSQL Atualizado", ["novo.nosql@ufs.br"], ["79911110000"])
    mostrar(crud.read_usuarios(cpf), "usuarios após UPDATE")
    crud.update_curso(id_curso, "Engenharia de Dados", "Bacharelado", "Vespertino", "Itabaiana", "Graduação")
    mostrar(crud.read_cursos(id_curso), "cursos após UPDATE")
    crud.update_estudante(mat, 9, 2025)
    crud.update_vinculo(mat, id_vinc, id_curso, "Formando", "2026-12-15")
    mostrar(crud.read_estudantes(mat), "estudantes após UPDATE")
    _pausa(pausar)

    print("\n--- 4. DELETE ---")
    crud.delete_vinculo(mat, id_vinc)
    mostrar(crud.read_vinculos(mat), "vínculos do estudante após DELETE")
    crud.delete_estudante(mat)
    mostrar(crud.read_estudantes(mat), "estudantes após DELETE")
    crud.delete_curso(id_curso)
    mostrar(crud.read_cursos(id_curso), "cursos após DELETE")
    crud.delete_usuario(cpf)
    mostrar(crud.read_usuarios(cpf), "usuarios após DELETE")


def menu_usuario():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    if op == "1":
        cpf = int(input("CPF (só números): "))
        crud.insert_usuario(cpf, input("Nome: "), _opc(input("Nascimento (AAAA-MM-DD): ")),
                            _lista(input("E-mails (vírgula): ")), _lista(input("Telefones (vírgula): ")),
                            _opc(input("Login: ")), _opc(input("Senha: ")))
        mostrar(crud.read_usuarios(cpf), "usuarios")
    elif op == "2":
        mostrar(crud.read_usuarios(), "coleção usuarios")
    elif op == "3":
        cpf = int(input("CPF: "))
        mostrar(crud.read_usuarios(cpf), "antes")
        crud.update_usuario(cpf, input("Novo nome: "), _lista(input("E-mails (vírgula): ")),
                            _lista(input("Telefones (vírgula): ")))
        mostrar(crud.read_usuarios(cpf), "depois")
    elif op == "4":
        cpf = int(input("CPF a remover: "))
        crud.delete_usuario(cpf)
        mostrar(crud.read_usuarios(cpf), "usuarios após DELETE")


def menu_curso():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    campos = lambda: (input("Nome: "), _opc(input("Grau (Bacharelado/Licenciatura Plena): ")),
                      input("Turno (Matutino/Vespertino/Noturno/Turno Indefinido): ").strip(),
                      _opc(input("Campus: ")), _opc(input("Nível (Graduação/Mestrado/Doutorado/Lato): ")))
    if op == "1":
        cid = crud.insert_curso(*campos())
        if cid:
            mostrar(crud.read_cursos(cid), "cursos")
    elif op == "2":
        mostrar(crud.read_cursos(), "coleção cursos")
    elif op == "3":
        cid = int(input("id do curso: "))
        mostrar(crud.read_cursos(cid), "antes")
        crud.update_curso(cid, *campos())
        mostrar(crud.read_cursos(cid), "depois")
    elif op == "4":
        cid = int(input("id do curso a remover: "))
        crud.delete_curso(cid)
        mostrar(crud.read_cursos(cid), "cursos após DELETE")


def menu_estudante():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    if op == "1":
        mat = input("Matrícula (ex: E901): ").strip()
        crud.insert_estudante(mat, _opc(input("CPF (deve existir em usuarios): "), int),
                              _opc(input("MC: "), float), _opc(input("Ano ingresso: "), int))
        mostrar(crud.read_estudantes(mat), "estudantes")
    elif op == "2":
        mostrar(crud.read_estudantes(), "coleção estudantes")
    elif op == "3":
        mat = input("Matrícula: ").strip()
        mostrar(crud.read_estudantes(mat), "antes")
        crud.update_estudante(mat, _opc(input("Novo MC: "), float), _opc(input("Ano ingresso: "), int))
        mostrar(crud.read_estudantes(mat), "depois")
    elif op == "4":
        mat = input("Matrícula a remover: ").strip()
        crud.delete_estudante(mat)
        mostrar(crud.read_estudantes(mat), "estudantes após DELETE")


def menu_vinculo():
    op = input("[1] Inserir  [2] Listar  [3] Atualizar  [4] Remover : ").strip()
    if op == "1":
        mat = input("Matrícula do estudante: ").strip()
        crud.insert_vinculo(mat, _opc(input("id do curso: "), int), _opc(input("Data entrada (AAAA-MM-DD): ")),
                            _opc(input("Status (Ativo/Cancelada/Formando/Graduado): ")))
        mostrar(crud.read_vinculos(mat), "vínculos do estudante")
    elif op == "2":
        mostrar(crud.read_vinculos(), "vínculos (embutidos em estudantes)")
    elif op == "3":
        mat = input("Matrícula do estudante: ").strip()
        mostrar(crud.read_vinculos(mat), "antes")
        crud.update_vinculo(mat, int(input("id do vínculo: ")), _opc(input("id do curso: "), int),
                            _opc(input("Novo status: ")), _opc(input("Data saída (AAAA-MM-DD ou vazio): ")))
        mostrar(crud.read_vinculos(mat), "depois")
    elif op == "4":
        mat = input("Matrícula do estudante: ").strip()
        crud.delete_vinculo(mat, int(input("id do vínculo: ")))
        mostrar(crud.read_vinculos(mat), "vínculos após DELETE")


def menu():
    acoes = {"1": menu_usuario, "2": menu_estudante, "3": menu_vinculo, "4": menu_curso}
    while True:
        print("\n============ PARTE 2 - CRUD NOSQL (MongoDB / AWS EC2) ============")
        print("0. (Re)criar as 11 coleções e migrar os dados do PostgreSQL")
        print("1. USUARIOS     2. ESTUDANTES     3. VINCULOS     4. CURSOS")
        print("D. Demonstração automática (INSERT -> READ -> UPDATE -> DELETE)")
        print("S. Sair")
        op = input("Opção: ").strip().upper()
        try:
            if op == "0":
                migrar_dados_postgres_para_mongo()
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
