from chams.db import Forbidden, tx
from tests.helpers import DbTest


class DatabaseTest(DbTest):
    def test_seed_creates_five_clinics_and_demo_users(self):
        with tx(self.db) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM clinics").fetchone()[0], 5)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM users").fetchone()[0], 6)

    def test_unknown_user_is_refused(self):
        with self.assertRaises(Forbidden):
            self.u(999)
