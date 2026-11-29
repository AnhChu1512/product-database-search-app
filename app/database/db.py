import sqlite3

from app.database.schema import SCHEMA_SQL

from app.utils.paths import (
    get_database_path,
)


DATABASE_PATH = get_database_path()


def get_connection():
    """
    Create and return a connection to the SQLite database.
    """

    connection = sqlite3.connect(DATABASE_PATH)

    # Allow access to columns by name:
    connection.row_factory = sqlite3.Row

    # SQLite does not enforce foreign keys unless enabled.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """
    Create all database tables and indexes if they do not
    already exist.
    """

    connection = get_connection()

    try:
        connection.executescript(SCHEMA_SQL)
        connection.commit()

        print("Database initialized successfully.")
        print(f"Database location: {DATABASE_PATH}")

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()