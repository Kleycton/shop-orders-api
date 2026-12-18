"""
database.py — the connection between the API and the database.

What this file does:
    1. Reads DATABASE_URL from the .env file or the environment.
       - If it is not set, it uses a local SQLite file (shop.db), so the
         project runs with nothing to install.
       - To use PostgreSQL, set DATABASE_URL in .env (see .env.example).
         No other code needs to change — that is the point of SQLAlchemy:
         the same code talks to several databases.
    2. Creates the engine, which opens connections to the database.
    3. Creates SessionLocal, a factory of sessions. Each HTTP request uses
       one session (one "conversation" with the database) and closes it.
    4. Creates Base, the parent class of every model (see models.py).
       Base knows how to create the tables (Base.metadata.create_all).
    5. Provides get_db(), a FastAPI dependency: endpoints that need the
       database write `db: Session = Depends(get_db)` and FastAPI opens
       and closes the session automatically.
"""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load variables from the .env file (if it exists) into the environment.
load_dotenv()

# Database URL. Default: SQLite in a local file called shop.db.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./shop.db")

# SQLite only allows one thread per connection by default; this argument
# turns that check off, because the FastAPI server uses several threads.
# PostgreSQL does not need it, so it is only used for SQLite.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

# The engine knows how to connect to the database and run SQL.
engine = create_engine(DATABASE_URL, connect_args=connect_args)

# Session factory: every call to SessionLocal() gives a new session.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for every model. Each table (Customer, Product, ...) is a
# Python class that inherits from Base (see models.py).
Base = declarative_base()


def get_db():
    """FastAPI dependency: opens a session, hands it to the endpoint and
    closes it at the end — even if the endpoint raises an error."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
