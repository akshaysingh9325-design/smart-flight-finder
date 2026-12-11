import sys
from pathlib import Path

backend_script = Path(__file__).resolve().parent.parent / "backend" / "scripts" / "sql_terminal.py"
if not backend_script.exists():
    backend_script = Path(__file__).resolve().parent / "backend" / "scripts" / "sql_terminal.py"

sys.path.insert(0, str(backend_script.parent.parent))
from scripts.sql_terminal import main

if __name__ == "__main__":
    main()
