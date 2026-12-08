"""Wait for the configured database to accept connections before starting Gunicorn."""

import os
import sys
import time

from sqlalchemy import create_engine, text


def wait_for_database(max_attempts: int = 30, delay_seconds: float = 2.0) -> None:
    db_uri = os.environ.get("INFRASCAN_DATABASE_URI", "")
    if not db_uri or db_uri.startswith("sqlite"):
        return

    engine = create_engine(db_uri, pool_pre_ping=True)
    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"Database connection established (attempt {attempt}/{max_attempts}).", flush=True)
            engine.dispose()
            return
        except Exception as exc:
            print(
                f"Waiting for database (attempt {attempt}/{max_attempts}): {exc}",
                file=sys.stderr,
                flush=True,
            )
            time.sleep(delay_seconds)

    engine.dispose()
    print("Timed out waiting for database.", file=sys.stderr, flush=True)
    sys.exit(1)


if __name__ == "__main__":
    wait_for_database()
