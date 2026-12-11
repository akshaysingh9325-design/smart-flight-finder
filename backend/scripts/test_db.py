import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.database import engine, Base
import app.models  # Ensure models are imported so Base.metadata knows them
from sqlalchemy import inspect

def init_and_test_db():
    print("Testing connection to PostgreSQL...")
    try:
        with engine.connect() as conn:
            print("Successfully connected to PostgreSQL engine!")
            
        print("Creating all tables if they do not exist...")
        Base.metadata.create_all(bind=engine)
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"Tables currently in database: {tables}")
        
        expected = ["airports", "airlines", "users", "search_history", "saved_flights", "price_alerts"]
        missing = [t for t in expected if t not in tables]
        if missing:
            print(f"WARNING: Missing tables: {missing}")
            return False
        else:
            print("SUCCESS: All expected PostgreSQL tables verified!")
            return True
    except Exception as e:
        print(f"ERROR connecting or creating tables: {e}")
        return False

if __name__ == "__main__":
    success = init_and_test_db()
    sys.exit(0 if success else 1)
