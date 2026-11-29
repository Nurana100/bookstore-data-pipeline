"""sql/queries/ qovluğundakı bütün .sql fayllarını işlədib nəticəni çap edir.

İstifadə: python run_queries.py
"""
import os
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
DB_PATH = Path(os.environ.get("BOOKSTORE_DB", ROOT / "bookstore.db"))
conn = sqlite3.connect(DB_PATH)

for sql_file in sorted((ROOT / "sql" / "queries").glob("*.sql")):
    print(f"\n=== {sql_file.name} ===")
    result = pd.read_sql_query(sql_file.read_text(encoding="utf-8"), conn)
    print(result.to_string(index=False))

conn.close()