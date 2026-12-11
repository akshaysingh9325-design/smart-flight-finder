"""
Smart Flight Finder - Interactive Python SQL Terminal
Bypasses Windows Application Control restrictions on psql.exe
Allows running interactive SQL queries directly through Python!
"""
import sys
from pathlib import Path

# Add backend directory to Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import engine
from sqlalchemy import text

def run_query(sql_str):
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql_str))
            if result.returns_rows:
                rows = result.fetchall()
                if not rows:
                    print("(0 rows returned)")
                    return
                # Get column headers
                cols = list(result.keys())
                header_str = " | ".join(f"{c:<20}" for c in cols)
                print("-" * len(header_str))
                print(header_str)
                print("-" * len(header_str))
                for r in rows:
                    row_str = " | ".join(f"{str(v):<20}" for v in r)
                    print(row_str)
                print("-" * len(header_str))
                print(f"Total: {len(rows)} row(s)")
            else:
                conn.commit()
                print("Query executed successfully.")
    except Exception as e:
        print(f"SQL Error: {e}")

def main():
    print("=" * 65)
    print(" 🐘 PYTHON SQL TERMINAL (PostgreSQL 16: flight_finder_db)")
    print("=" * 65)
    print("Type any SQL query (e.g. 'SELECT * FROM airports LIMIT 5;')")
    print("Type 'tables' to see all tables.")
    print("Type 'exit' or 'quit' to close.")
    print("-" * 65)

    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        run_query(query)
        return

    while True:
        try:
            cmd = input("\nsql> ").strip()
            if not cmd:
                continue
            if cmd.lower() in ("exit", "quit", "\\q"):
                print("Goodbye!")
                break
            if cmd.lower() == "tables":
                cmd = "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;"
            run_query(cmd)
        except (KeyboardInterrupt, EOFError):
            print("\nExiting...")
            break

if __name__ == "__main__":
    main()
