"""Əsas skript: CSV -> təmizləmə -> SQLite.

İstifadə:
    python pipeline.py                 # ilk yükləmə (customers, products, orders_2026_08_10)
    python pipeline.py --incremental   # orders_2026_11_01.csv-ni üstünə əlavə edir

Skript istənilən qədər təkrar işlədilə bilər: nəticə eyni qalır.
Səbəb: hər cədvəldə PRIMARY KEY var və yazarkən "UPSERT" işlədirik
(sətir varsa yenilə, yoxdursa əlavə et).
"""
import argparse
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from checks import run_checks
from cleaning import clean_customers, clean_orders, clean_products, fill_missing_prices

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
DB_PATH = Path(os.environ.get("BOOKSTORE_DB", ROOT / "bookstore.db"))
SCHEMA = ROOT / "sql" / "schema.sql"

# Fayl adları tarixə görə sıralanır (08_10 < 11_01), buna görə mətn müqayisəsi
# "hansı fayl daha yenidir" sualına cavab verir.
INITIAL_ORDERS = "orders_2026_08_10.csv"
INCREMENTAL_ORDERS = "orders_2026_11_01.csv"


def read_csv(name: str) -> pd.DataFrame:
    """Hər şeyi mətn kimi oxu; boş xanalar '' qalsın (NaN olmasın)."""
    return pd.read_csv(RAW / name, dtype=str, keep_default_na=False)


# ---------------------------------------------------------------------------
# Yazma funksiyaları (UPSERT)
# ---------------------------------------------------------------------------

def upsert(conn, table: str, df: pd.DataFrame, key: str, guard: str = None):
    """df-in sətirlərini cədvələ yaz: key eynidirsə digər sütunları yenilə.

    guard: sütun adı. Verilərsə, mövcud sətir yalnız yeni məlumat köhnədən
    GERİDƏ DEYİLSƏ yenilənir (excluded.guard >= cədvəl.guard). Beləliklə köhnə
    fayl yenidən işlədilsə, yeni faylın yazdığı statusları əzə bilməz.
    """
    cols = list(df.columns)
    placeholders = ", ".join("?" for _ in cols)
    updates = ", ".join(f"{c} = excluded.{c}" for c in cols if c != key)
    where = f" WHERE excluded.{guard} >= {table}.{guard}" if guard else ""
    sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders}) "
           f"ON CONFLICT({key}) DO UPDATE SET {updates}{where}")
    # pandas None/NaN -> SQL NULL
    rows = [tuple(None if pd.isna(v) else v for v in row) for row in df.itertuples(index=False)]
    conn.executemany(sql, rows)


def save_rejected(conn, rejected: pd.DataFrame):
    for _, row in rejected.iterrows():
        raw = ",".join(str(row[c]) for c in
                       ["order_id", "order_ts", "customer_id", "product_id",
                        "quantity", "unit_price", "status"])
        conn.execute("INSERT OR REPLACE INTO rejected_orders VALUES (?, ?, ?)",
                     (row["order_id"], row["reason"], raw))


# ---------------------------------------------------------------------------
# İki rejim
# ---------------------------------------------------------------------------

def initial_load(conn, log):
    customers = clean_customers(read_csv("customers.csv"), log)
    products = clean_products(read_csv("products.csv"), log)

    # Sifarişləri təmizləmək üçün hansı müştəri/məhsulların mövcud olduğunu bilməliyik
    orders, rejected = clean_orders(
        read_csv(INITIAL_ORDERS),
        known_products=set(products["product_id"]),
        known_customers=set(customers["customer_id"]),
        log=log,
    )
    products = fill_missing_prices(products, orders, log)
    orders["source_file"] = INITIAL_ORDERS

    # Sıra vacibdir: əvvəl ölçülər, sonra fakt (xarici açar üçün)
    upsert(conn, "dim_customer", customers, key="customer_id")
    upsert(conn, "dim_product", products, key="product_id")
    upsert(conn, "fact_orders", orders, key="order_id", guard="source_file")
    save_rejected(conn, rejected)


def incremental_load(conn, log):
    """Yeni fayl: həm yeni sifarişlər, həm statusu dəyişmiş köhnələr var.
    Eyni upsert hər ikisini həll edir: yeni order_id -> əlavə, köhnə -> yenilə."""
    known_products = {r[0] for r in conn.execute("SELECT product_id FROM dim_product")}
    known_customers = {r[0] for r in conn.execute("SELECT customer_id FROM dim_customer")}
    if not known_products:
        raise SystemExit("Xəta: baza boşdur. Əvvəl ilk yükləməni işlədin: python pipeline.py")
    existing = {r[0]: r[1] for r in conn.execute("SELECT order_id, status FROM fact_orders")}

    orders, rejected = clean_orders(read_csv(INCREMENTAL_ORDERS),
                                    known_products, known_customers, log)

    orders["source_file"] = INCREMENTAL_ORDERS
    new = orders[~orders["order_id"].isin(existing)]
    changed = orders[orders["order_id"].isin(existing)
                     & (orders["order_id"].map(existing) != orders["status"])]
    log.append(f"incremental: {len(new)} yeni sifariş, {len(changed)} sifarişin statusu dəyişdi")

    upsert(conn, "fact_orders", orders, key="order_id", guard="source_file")
    save_rejected(conn, rejected)


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--incremental", action="store_true",
                        help="orders_2026_11_01.csv faylını mövcud məlumatın üzərinə yüklə")
    args = parser.parse_args()

    log = []
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))

    try:
        with conn:  # hamısı bir tranzaksiyada: xəta olsa heç nə yarımçıq yazılmır
            (incremental_load if args.incremental else initial_load)(conn, log)
    except Exception:
        conn.close()
        raise

    print("Təmizləmə jurnalı:")
    for line in log:
        print("  -", line)

    for table in ["dim_customer", "dim_product", "fact_orders", "rejected_orders"]:
        n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {n} sətir")

    ok = run_checks(conn)
    conn.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()