"""Pipeline-ın uçdan-uca testi: idempotentlik və fayl sırasından asılı olmama.

Hər test müvəqqəti bazadan istifadə edir (BOOKSTORE_DB), əsas bookstore.db-yə toxunmur.
"""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
TABLES = ["dim_customer", "dim_product", "fact_orders", "rejected_orders"]


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "test.db")

    def tearDown(self):
        self.tmp.cleanup()

    def run_pipeline(self, *args):
        env = {**os.environ, "BOOKSTORE_DB": self.db}
        r = subprocess.run([sys.executable, str(ROOT / "pipeline.py"), *args],
                           env=env, capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def snapshot(self):
        conn = sqlite3.connect(self.db)
        snap = {t: conn.execute(f"SELECT * FROM {t} ORDER BY 1, 2").fetchall() for t in TABLES}
        conn.close()
        return snap

    def test_incremental_on_empty_db_fails_and_loads_nothing(self):
        env = {**os.environ, "BOOKSTORE_DB": self.db}
        r = subprocess.run([sys.executable, str(ROOT / "pipeline.py"), "--incremental"],
                           env=env, capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)
        snap = self.snapshot()
        self.assertEqual(snap["fact_orders"], [])
        self.assertEqual(snap["rejected_orders"], [])

    def test_initial_load_twice_is_identical(self):
        self.run_pipeline()
        first = self.snapshot()
        self.run_pipeline()
        self.assertEqual(first, self.snapshot())

    def test_incremental_twice_is_identical(self):
        self.run_pipeline()
        self.run_pipeline("--incremental")
        first = self.snapshot()
        self.run_pipeline("--incremental")
        self.assertEqual(first, self.snapshot())

    def test_incremental_adds_60_and_refunds_8(self):
        self.run_pipeline()
        before = self.snapshot()["fact_orders"]
        self.run_pipeline("--incremental")
        after = self.snapshot()["fact_orders"]
        self.assertEqual(len(before), 2374)
        self.assertEqual(len(after), 2434)
        b = {r[0]: r[7] for r in before}
        a = {r[0]: r[7] for r in after}
        changed = [k for k in b if b[k] != a[k]]
        self.assertEqual(len(changed), 8)
        self.assertTrue(all(b[k] == "completed" and a[k] == "refunded" for k in changed))

    def test_rerunning_initial_after_incremental_keeps_new_statuses(self):
        """Əvvəlki README xəbərdarlığı: bu test artıq keçməlidir."""
        self.run_pipeline()
        self.run_pipeline("--incremental")
        after_incremental = self.snapshot()
        self.run_pipeline()  # köhnə fayl yenidən
        self.assertEqual(after_incremental, self.snapshot())


if __name__ == "__main__":
    unittest.main()
