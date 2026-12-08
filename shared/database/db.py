from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from shared.config.settings import settings

# Handle SQLite connect_args for multithreading
connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from shared.database import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    # Safely migrate new columns into SQLite schema
    with engine.connect() as conn:
        for alter_sql in [
            "ALTER TABLE inspection_images ADD COLUMN is_calibrated BOOLEAN DEFAULT 0",
            "ALTER TABLE inspection_images ADD COLUMN mm_per_pixel FLOAT",
            "ALTER TABLE inspection_images ADD COLUMN calibration_reference_mm FLOAT",
            "ALTER TABLE analysis_results ADD COLUMN heatmap_image_path VARCHAR(255)",
            "ALTER TABLE detected_cracks ADD COLUMN is_calibrated BOOLEAN DEFAULT 0"
        ]:
            try:
                conn.execute(text(alter_sql))
                conn.commit()
            except Exception:
                pass
