from datetime import datetime, timezone
from random import Random

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from .conexao import obter_banco
from .repositorio import demonstrar_validacao, preparar_banco


def popular(db):
    categorias = {
        "Dados": ["Python", "Pandas", "SQL", "MongoDB", "Visualização", "Estatística"],
        "Programação": ["Java", "JavaScript", "HTML e CSS", "Git", "APIs REST", "Testes"],
        "Design": ["Figma", "UX", "Tipografia", "Design Visual", "Acessibilidade", "Prototipagem"],
        "Gestão": ["Projetos", "Finanças", "Logística", "Vendas", "Liderança", "Processos"],
        "Idiomas": ["Inglês", "Espanhol", "Francês", "Italiano", "Alemão", "Português"],
    }
    rng = Random(42)
    agora = datetime.now(timezone.utc)
    cursos = [
        {"_id": ObjectId(), "titulo": titulo, "categoria": categoria,
         "carga_horaria": rng.choice([12, 20, 40]), "preco": rng.choice([0, 99.9, 149.9, 249.9]),
         "vagas": rng.randint(12, 40) - 1, "tags": [categoria.lower(), "iniciante"],
         "instrutor": {"nome": f"Equipe {categoria}", "email": "equipe@example.com"},
         "modulos": [{"ordem": i, "titulo": f"{titulo} — parte {i}",
                      "aulas": ["Conceitos", "Exercícios"]} for i in range(1, rng.randint(3, 6) + 1)]}
        for categoria, titulos in categorias.items() for titulo in titulos
    ]
    alunos = [{"_id": ObjectId(), "nome": f"Aluno {i:02}", "email": f"aluno{i:02}@example.com",
               "data_cadastro": agora} for i in range(1, 11)]
    matriculas = []
    for i, curso in enumerate(cursos):
        progresso = rng.choice([0, 25, 50, 75, 100])
        matricula = {"aluno_id": alunos[i % len(alunos)]["_id"], "curso_id": curso["_id"],
                     "data": agora, "progresso": progresso, "concluida": progresso == 100}
        if matricula["concluida"]:
            matricula["nota"] = rng.randint(1, 5)
        matriculas.append(matricula)

    controle = db["_cargas"]

    def inserir(sessao):
        controle.insert_one({"_id": "aprenda-mais-v1"}, session=sessao)
        db.cursos.insert_many(cursos, session=sessao)
        db.alunos.insert_many(alunos, session=sessao)
        db.matriculas.insert_many(matriculas, session=sessao)

    # O marcador e os dados são confirmados juntos.
    try:
        with db.client.start_session() as sessao:
            sessao.with_transaction(inserir)
    except DuplicateKeyError:
        if controle.find_one({"_id": "aprenda-mais-v1"}):
            return False
        raise
    return True


if __name__ == "__main__":
    banco = obter_banco()
    try:
        preparar_banco(banco)
        demonstrar_validacao(banco)
        if popular(banco):
            print("Inseridos 30 cursos em 5 categorias, 10 alunos e 30 matrículas.")
        else:
            print("A carga inicial já foi executada.")
    finally:
        banco.client.close()

