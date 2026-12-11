import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.database import engine
from sqlalchemy import text

def clear_search_history():
    print("=" * 60)
    print(" 🧹 CLEARING FLIGHT SEARCH HISTORY FROM DATABASE")
    print("=" * 60)
    try:
        with engine.connect() as conn:
            # Count current searches
            count_res = conn.execute(text("SELECT COUNT(*) FROM search_history;"))
            total = count_res.scalar()
            print(f"Found {total} search record(s) in 'search_history' table.")

            # Clear search history table
            conn.execute(text("TRUNCATE TABLE search_history RESTART IDENTITY;"))
            conn.commit()
            print("✅ Successfully cleared all flight search history!")
            print("The 'search_history' table is now completely empty (0 records).")
    except Exception as e:
        print(f"❌ Error clearing data: {e}")
    print("=" * 60)

if __name__ == "__main__":
    clear_search_history()
