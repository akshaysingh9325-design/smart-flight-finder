from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_FALLBACK_SQLITE_URL = f"sqlite:///{(_BACKEND_DIR / 'flight_finder.db').as_posix()}"


def _build_engine():
    """Create a SQLAlchemy engine, falling back to local SQLite if PostgreSQL is unreachable."""
    db_url = settings.DATABASE_URL
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    if db_url.startswith("sqlite:///./"):
        rel_name = db_url[len("sqlite:///./"):]
        abs_db_path = (_BACKEND_DIR / rel_name).as_posix()
        db_url = f"sqlite:///{abs_db_path}"

    if db_url.startswith("sqlite"):
        return create_engine(
            db_url,
            connect_args={"check_same_thread": False}
        )

    pg_engine = create_engine(
        db_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        connect_args={"connect_timeout": 2},
    )
    try:
        with pg_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return pg_engine
    except Exception as exc:
        pg_engine.dispose()
        print(f"PostgreSQL unavailable ({type(exc).__name__}); using local SQLite database flight_finder.db")
        return create_engine(
            _FALLBACK_SQLITE_URL,
            connect_args={"check_same_thread": False}
        )


engine = _build_engine()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """Dependency that provides a database session to API route handlers."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
