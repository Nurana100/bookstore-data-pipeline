"""sql/queries/ qovluğundakı bütün .sql fayllarını işlədib nəticəni çap edir.

İstifadə: python run_queries.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
conn = sqlite3.connect(ROOT / "bookstore.db")

for sql_file in sorted((ROOT / "sql" / "queries").glob("*.sql")):
    print(f"\n=== {sql_file.name} ===")
    result = pd.read_sql_query(sql_file.read_text(encoding="utf-8"), conn)
    print(result.to_string(index=False))

conn.close()