
import os
import re
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
EXPECTED_DATABASE_NAME = os.getenv("INFRASCAN_EXPECTED_DATABASE_NAME")

# Docker validation requires a fixed in-network database endpoint and name.
# Reject a bad URL before SQLAlchemy can open a socket; the listener below then
# verifies the live database immediately before every DML/DDL statement.
if EXPECTED_DATABASE_NAME:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is required for the guarded validation database")
    parsed_url = make_url(DATABASE_URL)
    if parsed_url.host != "db" or parsed_url.database != EXPECTED_DATABASE_NAME:
        raise RuntimeError("Database URL does not target the guarded validation database")

engine = create_engine(DATABASE_URL)

if EXPECTED_DATABASE_NAME:
    _WRITE_STATEMENT = re.compile(r"^\s*(?:--[^\n]*\n\s*)*([a-zA-Z]+)")
    _WRITE_VERBS = {"INSERT", "UPDATE", "DELETE", "MERGE", "CREATE", "ALTER", "DROP", "TRUNCATE", "GRANT", "REVOKE"}

    @event.listens_for(engine, "before_cursor_execute")
    def _guard_validation_database_before_write(connection, cursor, statement, parameters, context, executemany):
        match = _WRITE_STATEMENT.match(statement)
        if match and match.group(1).upper() in _WRITE_VERBS:
            cursor.execute("SELECT current_database()")
            current_database = cursor.fetchone()[0]
            if current_database != EXPECTED_DATABASE_NAME or current_database.casefold() == "infrascan_db":
                raise RuntimeError("Database write blocked: active database is not the authorized validation database")

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
