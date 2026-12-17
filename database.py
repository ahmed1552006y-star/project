"""Database access (Singleton).

`Database` is a Singleton: the whole application shares one configured
instance, and every request gets one SQLite connection through it.
"""
import os
import sqlite3

from flask import g, has_app_context

SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


class Database:
    _instance = None

    def __init__(self):
        self.path = None

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def configure(self, path):
        self.path = path
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)

    def _new_connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def connection(self):
        """Return the connection of the current request (or a new one outside a request)."""
        if has_app_context():
            if "_db" not in g:
                g._db = self._new_connection()
            return g._db
        return self._new_connection()

    def init_schema(self):
        conn = self._new_connection()
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()


def get_db():
    return Database.instance().connection()


def close_db(_error=None):
    conn = g.pop("_db", None)
    if conn is not None:
        conn.close()


def now_str():
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
