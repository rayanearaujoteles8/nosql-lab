from bson import ObjectId
from pymongo.errors import CollectionInvalid, DuplicateKeyError, WriteError


def preparar_banco(db):
    texto = {"bsonType": "string", "minLength": 1}
    validator = {"$jsonSchema": {
        "bsonType": "object",
        "required": ["titulo", "categoria", "preco", "vagas", "modulos"],
        "properties": {
            "titulo": texto, "categoria": texto,
            "preco": {"bsonType": ["int", "long", "double", "decimal"], "minimum": 0},
            "vagas": {"bsonType": ["int", "long"], "minimum": 0},
            "modulos": {"bsonType": "array"},
        },
    }}
    try:
        db.create_collection("cursos", validator=validator)
    except CollectionInvalid:
        db.command("collMod", "cursos", validator=validator,
                   validationLevel="strict", validationAction="error")
    db.cursos.create_index([("categoria", 1), ("preco", 1)])
    db.cursos.create_index("tags")
    db.alunos.create_index("email", unique=True)
    db.matriculas.create_index([("aluno_id", 1), ("curso_id", 1)], unique=True)
    db.matriculas.create_index("curso_id")


def demonstrar_validacao(db):
    try:
        db.cursos.insert_one({"titulo": "Teste inválido", "categoria": "Teste",
                              "preco": -1, "vagas": 1, "modulos": []})
    except WriteError as erro:
        if erro.code == 121:
            print("Validação confirmada: preço negativo rejeitado (código 121).")
            return
        raise
    raise RuntimeError("O banco aceitou um preço negativo.")


class Repositorio:
    def __init__(self, db):
        self.db = db

    def buscar_cursos(self, categoria=None, preco_max=None, tag=None):
        filtros = {}
        if categoria:
            filtros["categoria"] = categoria
        if preco_max is not None:
            filtros["preco"] = {"$lte": preco_max}
        if tag:
            filtros["tags"] = tag
        return self.db.cursos.find(filtros, {"modulos": 0}).sort("titulo", 1)

    def adicionar_modulo(self, curso_id, modulo):
        if (type(modulo["ordem"]) is not int or modulo["ordem"] < 1
                or not modulo["titulo"].strip() or not isinstance(modulo["aulas"], list)
                or any(not isinstance(aula, str) for aula in modulo["aulas"])):
            raise ValueError("Informe ordem positiva, título e uma lista de aulas.")
        resultado = self.db.cursos.update_one(
            {"_id": ObjectId(curso_id), "modulos.ordem": {"$ne": modulo["ordem"]}},
            {"$push": {"modulos": {"$each": [modulo], "$sort": {"ordem": 1}}}},
        )
        if not resultado.matched_count:
            raise ValueError("Curso inexistente ou ordem de módulo já utilizada.")

    def matricular(self, aluno_id, curso_id):
        from datetime import datetime, timezone

        aluno_id, curso_id = ObjectId(aluno_id), ObjectId(curso_id)

        def operacao(sessao):
            aluno = self.db.alunos.update_one(
                {"_id": aluno_id}, {"$inc": {"versao_matriculas": 1}}, session=sessao)
            if not aluno.matched_count:
                raise ValueError("Aluno não encontrado.")
            curso = self.db.cursos.update_one(
                {"_id": curso_id, "vagas": {"$gt": 0}},
                {"$inc": {"vagas": -1}}, session=sessao)
            if not curso.matched_count:
                raise ValueError("Curso inexistente ou sem vagas.")
            return self.db.matriculas.insert_one(
                {"aluno_id": aluno_id, "curso_id": curso_id,
                 "data": datetime.now(timezone.utc), "progresso": 0, "concluida": False},
                session=sessao,
            ).inserted_id

        try:
            with self.db.client.start_session() as sessao:
                return sessao.with_transaction(operacao)
        except DuplicateKeyError as erro:
            raise ValueError("O aluno já está matriculado nesse curso.") from erro

    def atualizar_progresso(self, matricula_id, progresso):
        if type(progresso) is not int or not 0 <= progresso <= 100:
            raise ValueError("Informe um progresso inteiro de 0 a 100.")
        atualizacao = {"$set": {"progresso": progresso, "concluida": progresso == 100}}
        if progresso < 100:
            atualizacao["$unset"] = {"nota": ""}
        resultado = self.db.matriculas.update_one({"_id": ObjectId(matricula_id)}, atualizacao)
        if not resultado.matched_count:
            raise ValueError("Matrícula não encontrada.")

    def avaliar(self, matricula_id, nota):
        if type(nota) is not int or not 1 <= nota <= 5:
            raise ValueError("Informe uma nota inteira de 1 a 5.")
        resultado = self.db.matriculas.update_one(
            {"_id": ObjectId(matricula_id), "concluida": True}, {"$set": {"nota": nota}})
        if not resultado.matched_count:
            raise ValueError("Matrícula inexistente ou curso ainda não concluído.")

    def remover_aluno(self, aluno_id):
        aluno_id = ObjectId(aluno_id)

        def operacao(sessao):
            removido = self.db.alunos.delete_one({"_id": aluno_id}, session=sessao)
            if not removido.deleted_count:
                raise ValueError("Aluno não encontrado.")
            filtro = {"aluno_id": aluno_id}
            matriculas = list(self.db.matriculas.find(filtro, {"curso_id": 1}, session=sessao))
            for matricula in matriculas:
                self.db.cursos.update_one(
                    {"_id": matricula["curso_id"]}, {"$inc": {"vagas": 1}}, session=sessao)
            return self.db.matriculas.delete_many(filtro, session=sessao).deleted_count

        with self.db.client.start_session() as sessao:
            return sessao.with_transaction(operacao)

    def relatorio_vagas(self):
        return self.db.cursos.find({}, {"titulo": 1, "categoria": 1, "vagas": 1}).sort("vagas", 1)

    def relatorio_progresso(self):
        return self._agregar_cursos([{"$group": {
            "_id": "$curso_id", "matriculas": {"$sum": 1},
            "progresso_medio": {"$avg": "$progresso"},
            "concluidas": {"$sum": {"$cond": ["$concluida", 1, 0]}},
        }}])

    def relatorio_avaliacoes(self):
        return self._agregar_cursos([
            {"$match": {"concluida": True, "nota": {"$exists": True}}},
            {"$group": {"_id": "$curso_id", "avaliacoes": {"$sum": 1},
                        "nota_media": {"$avg": "$nota"}}},
        ])

    def _agregar_cursos(self, etapas):
        return self.db.matriculas.aggregate(etapas + [
            {"$lookup": {"from": "cursos", "localField": "_id",
                         "foreignField": "_id", "as": "curso"}},
            {"$set": {"curso": {"$arrayElemAt": ["$curso.titulo", 0]}}},
            {"$sort": {"curso": 1}},
        ])

