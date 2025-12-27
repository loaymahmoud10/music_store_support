import os
import sqlite3
import requests
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool
from langchain_community.utilities.sql_database import SQLDatabase

DB_FILE = "chinook.db"

# ---------------------------
# Database Setup
# ---------------------------

def initialize_local_db():
    """
    Create a local SQLite database from the Chinook SQL script if it doesn't exist.
    Also adds FavoriteGenre column if missing.
    """
    if os.path.exists(DB_FILE):
        print("Database already exists. Skipping initialization.")
        return

    print("Initializing local SQLite database...")

    # 1. Download the Chinook SQL script
    url = (
        "https://raw.githubusercontent.com/lerocha/chinook-database/master/"
        "ChinookDatabase/DataSources/Chinook_Sqlite.sql"
    )
    response = requests.get(url)
    response.raise_for_status()
    sql_script = response.text

    # 2. Create and persist to a local file
    connection = sqlite3.connect(DB_FILE, check_same_thread=False)
    connection.executescript(sql_script)
    connection.commit()
    connection.close()

    print("Database initialized and saved to chinook.db")

    # 3. Add FavoriteGenre column if missing
    add_favorite_genre_column()


def get_engine_for_chinook_db():
    """
    Return a SQLAlchemy engine connected to the persistent chinook.db file.
    """
    return create_engine(
        f"sqlite:///{DB_FILE}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def add_favorite_genre_column():
    """
    Ensure the FavoriteGenre column exists in the Customer table.
    """
    with engine.begin() as conn:
        result = conn.execute(text("PRAGMA table_info(Customer);")).fetchall()
        columns = [col[1] for col in result]

        if "FavoriteGenre" not in columns:
            print("Adding FavoriteGenre column to Customer table...")
            conn.execute(text("ALTER TABLE Customer ADD COLUMN FavoriteGenre NVARCHAR(40);"))
            print("FavoriteGenre column added successfully!")
        else:
            print("FavoriteGenre column already exists.")


def get_sql_database():
    """Wrapper to get a LangChain SQLDatabase object."""
    return SQLDatabase(engine)


# ---------------------------
# Preference Management
# ---------------------------

def update_favorite_genre(customer_id: int, genre: str):
    """
    Update the FavoriteGenre for a specific customer.
    """
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE Customer
                SET FavoriteGenre = :genre
                WHERE CustomerId = :customer_id
            """),
            {"genre": genre, "customer_id": customer_id}
        )


def get_favorite_genre(customer_id: int):
    """
    Retrieve the FavoriteGenre for a specific customer.
    Returns the genre string or None if not set.
    """
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT FavoriteGenre
                FROM Customer
                WHERE CustomerId = :customer_id
            """),
            {"customer_id": customer_id}
        ).fetchone()
        return result[0] if result else None


# ---------------------------
# Global Engine Initialization
# ---------------------------
# ✅ This ensures that other files can import `engine` directly
initialize_local_db()
engine = get_engine_for_chinook_db()

# ---------------------------
# Run as Script
# ---------------------------
if __name__ == "__main__":
    with engine.connect() as conn:
        tables = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table';"))
        print("Tables in DB:", [row[0] for row in tables])
