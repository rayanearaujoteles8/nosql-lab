import os

from pymongo import MongoClient


def obter_banco():
    return MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=5000)[
        os.environ["MONGO_DB"]
    ]

