"""MongoDB CRUD operations for the CS 340 animal shelter dashboard."""

import logging
import os

from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError


logger = logging.getLogger(__name__)


class DatabaseError(RuntimeError):
    """A database operation failed; messages never include driver details."""


class AnimalShelter:
    """CRUD with environment configuration and explicit bulk-write protection.

    Successful create returns True, read returns a list, and update/delete return
    counts. Invalid input raises ValueError; driver failures raise DatabaseError.
    Explicit constructor settings override environment variables.
    """

    def __init__(self, username=None, password=None, *, host=None, port=None,
                 database=None, collection=None, auth_source=None):
        username = username if username is not None else os.getenv("MONGODB_USERNAME")
        password = password if password is not None else os.getenv("MONGODB_PASSWORD")
        if not isinstance(username, str) or not username.strip():
            raise ValueError("MONGODB_USERNAME is required.")
        if not isinstance(password, str) or not password.strip():
            raise ValueError("MONGODB_PASSWORD is required.")

        host = host if host is not None else os.getenv("MONGODB_HOST", "localhost")
        port = port if port is not None else os.getenv("MONGODB_PORT", "27017")
        database = database if database is not None else os.getenv("MONGODB_DATABASE", "aac")
        collection = collection if collection is not None else os.getenv("MONGODB_COLLECTION", "animals")
        auth_source = auth_source if auth_source is not None else os.getenv("MONGODB_AUTH_SOURCE", "admin")
        for name, value in (("HOST", host), ("DATABASE", database),
                            ("COLLECTION", collection), ("AUTH_SOURCE", auth_source)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"MONGODB_{name} must be a nonempty string.")
        # A single hostname is accepted, never a URI containing credentials.
        if any(token in host for token in ("://", "@", "/", "?", ",")):
            raise ValueError("MONGODB_HOST must be a hostname, not a connection URI.")
        try:
            if isinstance(port, bool) or not isinstance(port, (str, int)):
                raise ValueError
            port = int(port)
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            raise ValueError("MONGODB_PORT must be an integer from 1 to 65535.") from None

        self.client = None
        try:
            # Keyword credentials avoid URI escaping and printable connection secrets.
            self.client = MongoClient(host=host, port=port, username=username,
                                      password=password, authSource=auth_source,
                                      serverSelectionTimeoutMS=5000,
                                      connectTimeoutMS=5000)
            self.database = self.client[database]
            self.collection = self.database[collection]
            # MongoClient is lazy; ping detects authentication/connectivity failures now.
            self.client.admin.command("ping")
        except (PyMongoError, ValueError, TypeError):
            if self.client is not None:
                self.client.close()
            logger.error("MongoDB connection failed.")
            raise DatabaseError("MongoDB connection failed; check configuration and server access.") from None

    @staticmethod
    def _require_dict(value, name, *, nonempty=False):
        if not isinstance(value, dict) or (nonempty and not value):
            raise ValueError(f"{name} must be a {'nonempty ' if nonempty else ''}dictionary.")

    @staticmethod
    def _check_bulk(query, allow_all):
        if not isinstance(allow_all, bool):
            raise ValueError("allow_all must be a boolean.")
        if not query and not allow_all:
            raise ValueError("Empty destructive queries require allow_all=True.")

    @staticmethod
    def _failure(operation):
        # Log only the operation; raw driver messages may contain connection details.
        logger.error("MongoDB %s failed.", operation)
        raise DatabaseError(f"MongoDB {operation} failed.") from None

    def create(self, data):
        """Insert a nonempty document; return True on success."""
        self._require_dict(data, "data", nonempty=True)
        try:
            self.collection.insert_one(data)
            return True
        except PyMongoError:
            self._failure("create")

    def read(self, query, projection=None, limit=None):
        """Read documents; {} is valid. limit must be a positive integer or None."""
        self._require_dict(query, "query")
        if projection is not None:
            self._require_dict(projection, "projection")
        if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0):
            raise ValueError("limit must be a positive integer or None.")
        try:
            with self.collection.find(query, projection) as cursor:
                if limit is not None:
                    cursor = cursor.limit(limit)
                return list(cursor)
        except PyMongoError:
            self._failure("read")

    def update(self, query, new_values, *, allow_all=False):
        """Apply $set; return modified count. Bulk updates require explicit opt-in."""
        self._require_dict(query, "query")
        self._require_dict(new_values, "new_values", nonempty=True)
        self._check_bulk(query, allow_all)
        try:
            return self.collection.update_many(query, {"$set": new_values}).modified_count
        except PyMongoError:
            self._failure("update")

    def delete(self, query, *, allow_all=False):
        """Delete matches; return deleted count. Bulk deletion requires opt-in."""
        self._require_dict(query, "query")
        self._check_bulk(query, allow_all)
        try:
            return self.collection.delete_many(query).deleted_count
        except PyMongoError:
            self._failure("delete")

    def ensure_indexes(self):
        """Idempotently request one compound index for all three rescue queries."""
        try:
            return self.collection.create_index([
                ("animal_type", ASCENDING),
                ("sex_upon_outcome", ASCENDING),
                ("breed", ASCENDING),
                ("age_upon_outcome_in_weeks", ASCENDING),
            ], name="rescue_type_sex_breed_age")
        except PyMongoError:
            self._failure("index creation")
