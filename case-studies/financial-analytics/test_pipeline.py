import unittest
import sqlite3
from build import load, validate, jde_to_date
from generate_data import main
class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        main()
    def setUp(self):
        self.db=load()
    def tearDown(self):
        self.db.close()
    def test_reconciliation(self):
        self.assertTrue(all(x["passed"] for x in validate(self.db)))
    def test_jde_leap_year(self):
        self.assertEqual(jde_to_date(124366),"2024-12-31")
        self.assertEqual(jde_to_date(126001),"2026-01-01")
        for bad in [125366,126000,126367]:
            with self.assertRaises(ValueError): jde_to_date(bad)
    def test_deduplicate_by_transaction_id(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO raw_erp SELECT * FROM raw_erp LIMIT 1")
    def test_invalid_project_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO raw_erp VALUES ('bad','UNKNOWN','LAB',126001,100)")
    def test_snapshot_not_per_line_latest(self):
        # Revision 4 is an approved full replacement containing only LAB.
        # Old cost codes must not silently carry across from version 2.
        self.db.execute("INSERT INTO raw_revision VALUES ('P100',4,'approved','2026-04-02','2026-04-05')")
        self.db.execute("INSERT INTO raw_budget VALUES ('P100',4,'LAB',12345)")
        self.assertEqual([tuple(r) for r in self.db.execute("SELECT cost_code,budget_cents FROM fact_budget WHERE project_id='P100'")],[('LAB',12345)])
    def test_future_approved_revision_excluded(self):
        self.db.execute("INSERT INTO raw_revision VALUES ('P100',4,'approved','2026-04-28','2026-05-01')")
        self.assertEqual(self.db.execute("SELECT revision FROM latest_approved_revision WHERE project_id='P100'").fetchone()[0],2)
    def test_same_day_transactions_aggregate(self):
        self.assertGreater(self.db.execute("SELECT MAX(transaction_count) FROM fact_actual_daily").fetchone()[0],1)
    def test_negative_credits_retained(self):
        self.assertGreater(self.db.execute("SELECT COUNT(*) FROM stg_actual WHERE amount_cents<0").fetchone()[0],0)
    def test_a_broken_join_is_detected(self):
        raw=self.db.execute("SELECT SUM(amount_cents) FROM raw_erp").fetchone()[0]
        multiplied=self.db.execute("SELECT SUM(amount_cents) FROM raw_erp e JOIN raw_budget b USING(project_id,cost_code)").fetchone()[0]
        self.assertNotEqual(raw,multiplied)
if __name__=="__main__": unittest.main(verbosity=2)
