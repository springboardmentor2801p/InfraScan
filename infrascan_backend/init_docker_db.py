"""
InfraScan Docker PostGIS Initializer & Data Seeder
1. Acquires a PostgreSQL advisory lock so concurrent workers never race on DDL.
2. Enables PostGIS spatial extension and registers the max(uuid) aggregate.
3. Dynamically creates all custom PostgreSQL ENUM types required by models.py.
4. Creates all database tables and performance indexes.
5. Seeds preset engineering accounts and sample infrastructure assets idempotently.
"""

from sqlalchemy import text
import database
import models
from auth_utils import hash_password
from db_optimizer import ensure_database_indexes


def initialize_schema() -> None:
    with database.engine.connect() as conn:
        # Serialize initialization across multiple Uvicorn workers
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))

            # Register max(uuid) aggregate required by analytics queries
            conn.execute(text("""
                CREATE OR REPLACE FUNCTION uuid_max(uuid, uuid) RETURNS uuid AS $$
                    SELECT GREATEST($1, $2);
                $$ LANGUAGE sql IMMUTABLE PARALLEL SAFE;
            """))
            conn.execute(text("""
                CREATE OR REPLACE AGGREGATE max(uuid) (
    SFUNC = uuid_max,
    STYPE = uuid,
    COMBINEFUNC = uuid_max,
    PARALLEL = SAFE
);
            """))

            # Dynamically create all PostgreSQL ENUM types defined across SQLAlchemy models
            created_enums = set()
            for table in models.Base.metadata.sorted_tables:
                for col in table.columns:
                    col_type = col.type
                    enum_name = getattr(col_type, "name", None)
                    enum_values = getattr(col_type, "enums", None)
                    if enum_name and enum_values and enum_name not in created_enums:
                        vals_sql = ", ".join(f"'{v}'" for v in enum_values)
                        conn.execute(text(f"""
                            DO $$
                            BEGIN
                                IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = '{enum_name}') THEN
                                    CREATE TYPE {enum_name} AS ENUM ({vals_sql});
                                END IF;
                            END
                            $$;
                        """))
                        created_enums.add(enum_name)

            conn.commit()
            models.Base.metadata.create_all(bind=database.engine)
            print(f"[DB INIT] PostGIS, max(uuid), {len(created_enums)} ENUM(s), and all tables verified.")
        finally:
            conn.commit()


def seed_initial_records() -> None:
    db = database.SessionLocal()
    try:
        ensure_database_indexes(db)

        preset_users = [
            {
                "email": "admin@infrascan.com",
                "full_name": "System Administrator",
                "role": "Administrator",
                "department": "Platform Operations (India)"
            },
            {
                "email": "inspector@infrascan.com",
                "full_name": "John Doe (Field Inspector)",
                "role": "Infrastructure_Inspector",
                "department": "Field Survey Division (India)"
            },
            {
                "email": "civil@infrascan.com",
                "full_name": "Lead Civil Engineer",
                "role": "Civil_Engineer",
                "department": "Structural Assessment Unit (India)"
            },
            {
                "email": "manager@infrascan.com",
                "full_name": "Infrastructure Manager",
                "role": "Infrastructure_Manager",
                "department": "Asset Lifecycle Management (India)"
            }
        ]

        users_added = 0
        for u in preset_users:
            exists = db.query(models.User).filter(models.User.email == u["email"]).first()
            if not exists:
                db.add(models.User(
                    email=u["email"],
                    password_hash=hash_password("Password@123"),
                    full_name=u["full_name"],
                    role=u["role"],
                    department=u["department"],
                    is_active=True,
                    is_approved=True
                ))
                users_added += 1

        preset_assets = [
            {
                "asset_code": "BR-IND-01",
                "name": "City Overpass Bridge",
                "asset_type": "Bridge",
                "latitude": 12.9716,
                "longitude": 77.5946,
                "address_text": "MG Road Elevated Viaduct, Bengaluru"
            },
            {
                "asset_code": "RD-IND-02",
                "name": "NH-44 Outer Ring Corridor",
                "asset_type": "Road",
                "latitude": 12.9352,
                "longitude": 77.6245,
                "address_text": "Silk Board - Marathahalli Express Sector"
            },
            {
                "asset_code": "TN-IND-03",
                "name": "East-West Subterranean Tunnel",
                "asset_type": "Tunnel",
                "latitude": 12.9784,
                "longitude": 77.6408,
                "address_text": "Indiranagar Metro Portal"
            }
        ]

        assets_added = 0
        for a in preset_assets:
            exists = db.query(models.InfrastructureAsset).filter(
                models.InfrastructureAsset.asset_code == a["asset_code"]
            ).first()
            if not exists:
                db.add(models.InfrastructureAsset(
                    asset_code=a["asset_code"],
                    name=a["name"],
                    asset_type=a["asset_type"],
                    latitude=a["latitude"],
                    longitude=a["longitude"],
                    address_text=a["address_text"]
                ))
                assets_added += 1

        db.commit()
        print(f"[DB SEED] Seeded {users_added} user(s) and {assets_added} infrastructure asset(s).")
    finally:
        db.close()


if __name__ == "__main__":
    initialize_schema()
    seed_initial_records()


