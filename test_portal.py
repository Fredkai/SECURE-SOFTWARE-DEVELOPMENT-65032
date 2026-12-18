import tempfile
import unittest
from pathlib import Path
from portal import Portal

class RegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Portal()
        cls.passwords = cls.app.seed()
        cls.tokens = {n:cls.app.login(n,pw) for n,pw in cls.passwords.items()}
        cls.base = cls.app.db.serialize()
        cls.app.db.close()

    def setUp(self):
        self.now = 0
        self.p = Portal(clock=lambda:self.now)
        self.addCleanup(self.p.db.close)
        self.p.db.deserialize(self.base)
        self.a,self.b,self.j = (self.tokens[n] for n in ('alice','ben','jo'))
        self.p.sessions = {token:(name,900,'registrar' if name == 'jo' else 'student') for name,token in self.tokens.items()}
        self.p.enroll(self.a,'alice','CS101')

    def test_01_owner_read(self):
        self.assertEqual(self.p.schedule(self.a,'alice'),['CS101'])

    def test_02_peer_read_denied(self):
        with self.assertRaises(PermissionError):
            self.p.schedule(self.b,'alice')

    def test_03_peer_write_denied_and_unchanged(self):
        with self.assertRaises(PermissionError):
            self.p.enroll(self.b,'alice','IT202')
        self.assertEqual(self.p.schedule(self.a,'alice'),['CS101'])

    def test_04_student_cannot_publish(self):
        with self.assertRaises(PermissionError):
            self.p.publish(self.a,'SE303')
        with self.assertRaises(ValueError):
            self.p.enroll(self.a,'alice','SE303')

    def test_05_registrar_can_read(self):
        self.assertEqual(self.p.schedule(self.j,'alice'),['CS101'])

    def test_06_registrar_can_publish(self):
        self.p.publish(self.j,'SE303')
        self.p.enroll(self.b,'ben','SE303')
        self.assertEqual(self.p.schedule(self.b,'ben'),['SE303'])

    def test_07_registrar_cannot_enroll_for_student(self):
        with self.assertRaises(PermissionError):
            self.p.enroll(self.j,'alice','IT202')

    def test_08_wrong_password_denied(self):
        with self.assertRaisesRegex(PermissionError,'Login failed'):
            self.p.login('alice','deliberately wrong')

    def test_09_logout_invalidates_access(self):
        self.p.logout(self.a)
        with self.assertRaises(PermissionError):
            self.p.schedule(self.a,'alice')

    def test_10_expiry_boundary(self):
        self.now = 899
        self.assertEqual(self.p.schedule(self.a,'alice'),['CS101'])
        self.now = 900
        with self.assertRaises(PermissionError):
            self.p.schedule(self.a,'alice')

    def test_11_course_format_and_catalog(self):
        for code in ('CS101 ', 'a', 'AA999', 'CS101'*100, None):
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.p.enroll(self.a,'alice',code)
        self.assertEqual(self.p.schedule(self.a,'alice'),['CS101'])

    def test_12_log_records_denial_without_token(self):
        with self.assertRaises(PermissionError):
            self.p.schedule(self.b,'alice')
        log = self.p.db.execute('SELECT * FROM audit ORDER BY rowid').fetchall()
        self.assertEqual(log[-1][1:],('ben','read','denied'))
        for secret in [*self.tokens.values(),*self.passwords.values()]:
            self.assertNotIn(secret,str(log))

    def test_13_persistence_after_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'data.db'
            db = Portal(path)
            self.p.db.backup(db.db)
            db.db.close()
            db = Portal(path)
            try:
                fresh = db.login('alice',self.passwords['alice'])
                self.assertEqual(db.schedule(fresh,'alice'),['CS101'])
            finally:
                db.db.close()

    def test_14_duplicate_is_idempotent(self):
        self.p.enroll(self.a,'alice','CS101')
        self.assertEqual(self.p.schedule(self.a,'alice'),['CS101'])

if __name__ == '__main__':
    unittest.main(verbosity=2)
