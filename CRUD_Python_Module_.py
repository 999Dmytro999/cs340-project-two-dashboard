from pymongo import MongoClient
from pymongo.errors import PyMongoError


class AnimalShelter(object):
    """CRUD operations for Animal collection in MongoDB"""

    def __init__(self, username, password):
        USER = username
        PASS = password
        HOST = 'localhost'
        PORT = 27017
        DB = 'aac'
        COL = 'animals'

        self.client = MongoClient(
            'mongodb://%s:%s@%s:%d/?authSource=admin' % (USER, PASS, HOST, PORT)
        )
        self.database = self.client[DB]
        self.collection = self.database[COL]

    def create(self, data):
        """Insert a document into the animals collection."""
        if data is not None and isinstance(data, dict):
            try:
                self.collection.insert_one(data)
                return True
            except PyMongoError as e:
                print("Create error:", e)
                return False
        else:
            raise ValueError("Nothing to save, because data parameter is empty")

    def read(self, query):
        """Query documents from the animals collection."""
        if query is not None and isinstance(query, dict):
            try:
                data = self.collection.find(query)
                return list(data)
            except PyMongoError as e:
                print("Read error:", e)
                return []
        else:
            raise ValueError("Query parameter is empty")

    def update(self, query, new_values):
        """Update document(s) in the animals collection."""
        if query is not None and isinstance(query, dict) and new_values is not None and isinstance(new_values, dict):
            try:
                result = self.collection.update_many(query, {"$set": new_values})
                return result.modified_count
            except PyMongoError as e:
                print("Update error:", e)
                return 0
        else:
            raise ValueError("Query or new_values parameter is empty or invalid")

    def delete(self, query):
        """Delete document(s) from the animals collection."""
        if query is not None and isinstance(query, dict):
            try:
                result = self.collection.delete_many(query)
                return result.deleted_count
            except PyMongoError as e:
                print("Delete error:", e)
                return 0
        else:
            raise ValueError("Query parameter is empty")
