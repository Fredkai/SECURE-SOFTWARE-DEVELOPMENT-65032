"""Policy checks for synthetic accounts in an in-memory database."""
import unittest
from portal import Portal

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.service = Portal(clock=lambda:self.now)
        self.addCleanup(self.service.db.close)
        self.credentials = self.service.seed()

    def test_role_change_requires_new_sign_in(self):
        service = self.service
        token = service.login("alice", self.credentials["alice"])
        # Simulate an approved change performed by the database administrator.
        with service.db:
            service.db.execute("UPDATE users SET role='registrar' WHERE name='alice'")
        with self.assertRaises(PermissionError):
            service.schedule(token, "alice")
        fresh = service.login("alice", self.credentials["alice"])
        self.assertEqual(service.schedule(fresh,"alice"), [])

    def test_unknown_session_denied(self):
        with self.assertRaises(PermissionError):
            self.service.schedule("absent", "alice")

    def test_default_deny_unknown_action(self):
        token = self.service.login("ben", self.credentials["ben"])
        with self.assertRaises(PermissionError):
            self.service._authorize(token,"unknown","ben")


    def test_new_login_ends_previous_session(self):
        first=self.service.login('ben',self.credentials['ben'])
        second=self.service.login('ben',self.credentials['ben'])
        with self.assertRaises(PermissionError):
            self.service.home(first)
        self.assertEqual(self.service.home(second)[0], 'ben')

    def test_cooldown_expires(self):
        self.service.failures['jo'] = [0]*5
        with self.assertRaises(PermissionError):
            self.service.login('jo',self.credentials['jo'])
        self.now=60
        self.assertTrue(self.service.login('jo',self.credentials['jo']))

    def test_generated_course_codes(self):
        import itertools
        for parts in itertools.product('B8 @',repeat=5):
            code=''.join(parts)
            expected=code=='BB888'
            try:
                self.service._check(code)
                accepted=True
            except ValueError:
                accepted=False
            self.assertEqual(accepted,expected)
