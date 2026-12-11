"""
Smart Flight Finder - Root Database Inspector Wrapper
Runs backend/scripts/check_database.py directly.
"""
import sys
import subprocess
from pathlib import Path

backend_script = Path(__file__).resolve().parent / "backend" / "scripts" / "check_database.py"

if not backend_script.exists():
    # If placed in root/scripts/check_database.py:
    backend_script = Path(__file__).resolve().parent.parent / "backend" / "scripts" / "check_database.py"

if backend_script.exists():
    sys.path.insert(0, str(backend_script.parent.parent))
    from app.database import engine
    from sqlalchemy import text
    from scripts.check_database import inspect_database
    inspect_database()
else:
    print(f"Error: Could not locate {backend_script}")
