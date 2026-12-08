"""Apply the reviewed feature migration only to InfraScan_validation_db."""
from pathlib import Path
import os
import subprocess

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url


ROOT = Path(__file__).resolve().parents[2]
TARGET_DB = "InfraScan_validation_db"
PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")
MIGRATION = ROOT / "backend" / "migrations" / "20261116_add_mapping_and_maintenance.sql"


def main() -> int:
    raw_url = dotenv_values(ROOT / "backend" / ".env").get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw_url:
        raise SystemExit("DATABASE_URL is not configured.")
    url = make_url(raw_url)
    if url.database != "InfraScan_db":
        raise SystemExit("Configured source is not InfraScan_db; refusing to select a different source.")
    target_url = url.set(database=TARGET_DB)
    engine = create_engine(target_url)
    try:
        inspector = inspect(engine)
        if not inspector.has_table("assets") or not inspector.has_table("uploaded_images"):
            raise SystemExit("Restored base schema is missing; migration was not applied.")
        if inspector.has_table("maintenance_records"):
            raise SystemExit("maintenance_records already exists; inspect the target manually; migration not applied.")
        asset_columns = {column["name"] for column in inspector.get_columns("assets")}
        if {"latitude", "longitude", "updated_at"} & asset_columns:
            raise SystemExit("Feature columns partially exist; inspect the target manually; migration not applied.")
    finally:
        engine.dispose()

    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password
    result = subprocess.run(
        [
            str(PG_BIN / "psql.exe"), "-X", "--single-transaction",
            "--set", "ON_ERROR_STOP=on", "--host", url.host or "localhost",
            "--port", str(url.port or 5432), "--username", url.username or "postgres",
            "--dbname", TARGET_DB, "--file", str(MIGRATION),
        ],
        env=env, capture_output=True, text=True,
    )
    if result.returncode:
        raise SystemExit("Migration failed and was rolled back transactionally:\n" + result.stderr)
    print("migration_target=InfraScan_validation_db")
    print(result.stdout.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
