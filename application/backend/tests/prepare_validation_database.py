"""Create/restore the isolated PostgreSQL validation database from a verified dump.

Run only after reviewing the backup and receiving the required database-write approval.
This script never drops or overwrites an existing database.
"""
from pathlib import Path
import os
import subprocess
import sys

import psycopg
from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from psycopg import sql


ROOT = Path(__file__).resolve().parents[2]
PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")
SOURCE_DB = "InfraScan_db"
TARGET_DB = "InfraScan_validation_db"


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: prepare_validation_database.py <verified-custom-format-backup>")
    backup = Path(sys.argv[1]).expanduser().resolve()
    if not backup.is_file() or backup.stat().st_size == 0:
        raise SystemExit("Backup file is missing or empty; no database action was taken.")

    env_values = dotenv_values(ROOT / "backend" / ".env")
    raw_url = env_values.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw_url:
        raise SystemExit("DATABASE_URL is not configured; no database action was taken.")
    source_url = make_url(raw_url)
    if source_url.database != SOURCE_DB:
        raise SystemExit("Configured source is not InfraScan_db; no database action was taken.")

    restore_list = subprocess.run(
        [str(PG_BIN / "pg_restore.exe"), "--list", str(backup)],
        capture_output=True, text=True,
    )
    if restore_list.returncode:
        raise SystemExit("Backup failed pg_restore --list verification; no database action was taken.")

    source_engine = create_engine(source_url)
    with source_engine.connect() as connection:
        source_tables = sorted(inspect(connection).get_table_names())
        source_counts = {
            table: connection.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one()
            for table in source_tables
        }

    admin_conn = psycopg.connect(
        host=source_url.host, port=source_url.port or 5432,
        dbname="postgres", user=source_url.username,
        password=source_url.password,
    )
    admin_conn.autocommit = True
    try:
        if admin_conn.execute(
            "SELECT EXISTS (SELECT 1 FROM pg_database WHERE datname = %s)", (TARGET_DB,)
        ).fetchone()[0]:
            raise SystemExit(f"{TARGET_DB} already exists; it was not modified.")
        can_create = admin_conn.execute(
            "SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname = current_user"
        ).fetchone()[0]
        if not can_create:
            raise SystemExit("Configured PostgreSQL role lacks CREATEDB; no database was created.")
        admin_conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TARGET_DB)))
    finally:
        admin_conn.close()

    env = os.environ.copy()
    if source_url.password:
        env["PGPASSWORD"] = source_url.password
    restored = subprocess.run(
        [
            str(PG_BIN / "pg_restore.exe"), "--exit-on-error", "--single-transaction",
            "--host", source_url.host or "localhost", "--port", str(source_url.port or 5432),
            "--username", source_url.username or "postgres", "--dbname", TARGET_DB, str(backup),
        ],
        env=env, capture_output=True, text=True,
    )
    if restored.returncode:
        raise SystemExit(
            "Restore failed. The newly created validation database was not dropped or reset. "
            "Inspect it and restore from the verified backup after resolving the error.\n"
            + restored.stderr
        )

    target_engine = create_engine(source_url.set(database=TARGET_DB))
    with target_engine.connect() as connection:
        target_tables = sorted(inspect(connection).get_table_names())
        target_counts = {
            table: connection.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one()
            for table in target_tables
        }
    source_engine.dispose()
    target_engine.dispose()

    if source_tables != target_tables or source_counts != target_counts:
        raise SystemExit(
            "Restore verification mismatch; validation database was preserved for inspection. "
            f"Source tables/counts: {source_tables}/{source_counts}; "
            f"target tables/counts: {target_tables}/{target_counts}"
        )
    print("created_database=InfraScan_validation_db")
    print("restored_tables=", target_tables)
    print("restored_row_counts=", target_counts)
    print("restore_list_entries=", sum(
        1 for line in restore_list.stdout.splitlines()
        if line.strip() and not line.lstrip().startswith(";")
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
