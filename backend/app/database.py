
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import os

# Load variables from backend/.env
load_dotenv()

environment = os.getenv("ENVIRONMENT", "").lower()
is_local = environment == "local"
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    if not is_local:
        raise RuntimeError(
            "DATABASE_URL must be set when ENVIRONMENT is not local."
        )
    print("[WARNING] DATABASE_URL is not set; using temporary SQLite for local development.")
    DATABASE_URL = "sqlite:///./temp_fallback.db"

# Railway, Neon, Cloud SQL, and cloud providers provide 'postgres://' or 'postgresql://'.
# SQLAlchemy with the modern 'psycopg' (v3) driver requires 'postgresql+psycopg://'.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql+psycopg2://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://") and not DATABASE_URL.startswith("postgresql+psycopg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        echo=environment == "local",
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        DATABASE_URL,
        echo=environment == "local",
        pool_pre_ping=True,
    )


SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

