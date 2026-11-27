from pprint import pprint

from bson.errors import InvalidId
from pymongo.errors import PyMongoError

from .conexao import obter_banco
from .repositorio import Repositorio


def exibir(documentos):
    encontrou = False
    for documento in documentos:
        encontrou = True
        pprint(documento, sort_dicts=False)
    if not encontrou:
        print("Nenhum registro encontrado.")


def buscar(repo):
    categoria = input("Categoria (Enter para todas): ").strip()
    preco = input("Preço máximo (Enter para ignorar): ").strip()
    tag = input("Tag (Enter para todas): ").strip()
    exibir(repo.buscar_cursos(categoria, float(preco.replace(",", ".")) if preco else None, tag))


def main():
    db = obter_banco()
    repo = Repositorio(db)

    def matricular():
        identificador = repo.matricular(input("ID do aluno: ").strip(),
                                        input("ID do curso: ").strip())
        print(f"Matrícula criada: {identificador}")

    def atualizar():
        repo.atualizar_progresso(input("ID da matrícula: ").strip(),
                                  int(input("Progresso (0 a 100): ")))
        print("Progresso atualizado.")

    def avaliar():
        repo.avaliar(input("ID da matrícula: ").strip(), int(input("Nota (1 a 5): ")))
        print("Avaliação salva.")

    opcoes = {
        "1": ("Buscar cursos", lambda: buscar(repo)),
        "2": ("Matricular aluno", matricular),
        "3": ("Atualizar progresso", atualizar),
        "4": ("Avaliar curso", avaliar),
        "5": ("Relatório de vagas", lambda: exibir(repo.relatorio_vagas())),
        "6": ("Relatório de progresso", lambda: exibir(repo.relatorio_progresso())),
        "7": ("Relatório de avaliações", lambda: exibir(repo.relatorio_avaliacoes())),
        "8": ("Listar alunos", lambda: exibir(db.alunos.find({}, {"nome": 1, "email": 1}))),
        "9": ("Listar matrículas", lambda: exibir(db.matriculas.find())),
    }
    try:
        while True:
            print("\nAprenda+")
            for numero, (titulo, _) in opcoes.items():
                print(f"{numero} - {titulo}")
            print("0 - Sair")
            escolha = input("Opção: ").strip()
            if escolha == "0":
                return
            if escolha not in opcoes:
                print("Opção inválida.")
                continue
            try:
                opcoes[escolha][1]()
            except (ValueError, InvalidId, PyMongoError) as erro:
                print(f"Operação não concluída: {erro}")
    except (EOFError, KeyboardInterrupt):
        print("\nMenu encerrado.")
    finally:
        db.client.close()


if __name__ == "__main__":
    main()

