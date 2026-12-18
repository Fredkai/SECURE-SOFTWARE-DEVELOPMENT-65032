"""Offline course exercise. Only synthetic accounts and a local SQLite database."""
import hashlib
import hmac
import re
import secrets
import sqlite3
import time

def derive(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=96*1024**2)

class Portal:
    def __init__(self, path=":memory:", clock=time.monotonic):
        self.db = sqlite3.connect(path)
        self.clock = clock
        self.sessions = {}
        self.failures = {}
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                name TEXT PRIMARY KEY, role TEXT NOT NULL, salt BLOB NOT NULL, digest BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS courses (code TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS enrollments (
                owner TEXT, course TEXT, PRIMARY KEY(owner, course));
            CREATE TABLE IF NOT EXISTS audit (
                stamp TEXT DEFAULT CURRENT_TIMESTAMP, actor TEXT, action TEXT, outcome TEXT);
            INSERT OR IGNORE INTO courses VALUES ('CS101'), ('IT202');
        """)

    def seed(self, supplied=None):
        # The local test harness gives each synthetic user a fresh, random password.
        passwords = {}
        with self.db:
            for name, role in [('alice','student'),('ben','student'),('jo','registrar')]:
                passwords[name] = supplied[name] if supplied else secrets.token_urlsafe(24)
                salt = secrets.token_bytes(16)
                self.db.execute('INSERT INTO users VALUES (?,?,?,?)',
                                (name, role, salt, derive(passwords[name],salt)))
        return passwords

    def _record(self, actor, action, result):
        with self.db:
            self.db.execute('INSERT INTO audit(actor,action,outcome) VALUES (?,?,?)',
                            (actor,action,result))

    def login(self, name, password):
        now = self.clock()
        bucket = name if name in ('alice','ben','jo') else 'unknown'
        recent = [t for t in self.failures.get(bucket, []) if now-t < 60]
        if len(recent) >= 5:
            self._record('unknown','login','limited')
            raise PermissionError('Login failed')
        row = self.db.execute('SELECT salt,digest,role FROM users WHERE name=?',(name,)).fetchone()
        salt, expected, role = row or (bytes(16), bytes(64), None)
        if not hmac.compare_digest(derive(password,salt),expected) or row is None:
            self.failures[bucket] = recent + [now]
            self._record('unknown','login','denied')
            raise PermissionError('Login failed')
        self.failures.pop(bucket, None)
        self.sessions = {key:v for key,v in self.sessions.items()
                         if v[0] != name and v[1] > now}
        token = secrets.token_urlsafe(32)
        self.sessions[token] = (name, self.clock()+900, role)
        self._record(name,'login','allowed')
        return token

    def logout(self, token):
        self.sessions.pop(token, None)

    def _authorize(self, token, action, target=None):
        name, expiry, original_role = self.sessions.get(token, (None,0,None))
        if name is None or self.clock() >= expiry:
            self.logout(token)
            self._record('unknown',action,'denied')
            raise PermissionError('Access denied')
        row = self.db.execute('SELECT role FROM users WHERE name=?',(name,)).fetchone()
        role = row[0] if row else None
        if not role or role != original_role:
            self.logout(token)
            self._record(name,action,'reauthenticate')
            raise PermissionError('Access denied')
        own = role == 'student' and name == target
        allowed = ((action == 'home' and role in ('student','registrar'))
                   or (action == 'read' and (own or role == 'registrar'))
                   or (action == 'enroll' and own)
                   or (action == 'publish' and role == 'registrar'))
        self._record(name,action,'allowed' if allowed else 'denied')
        if not allowed:
            raise PermissionError('Access denied')
        return name

    def home(self, token):
        actor = self._authorize(token, 'home')
        courses = [r[0] for r in self.db.execute('SELECT code FROM courses ORDER BY code')]
        return actor, self.sessions[token][2], courses

    def schedule(self, token, owner):
        self._authorize(token, 'read', owner)
        return [r[0] for r in self.db.execute(
            'SELECT course FROM enrollments WHERE owner=? ORDER BY course',(owner,))]

    @staticmethod
    def _check(code):
        if not isinstance(code,str) or not re.fullmatch('[A-Z]{2}[0-9]{3}', code):
            raise ValueError('Invalid course')

    def enroll(self, token, owner, code):
        actor = self._authorize(token,'enroll',owner)
        self._check(code)
        if not self.db.execute('SELECT 1 FROM courses WHERE code=?',(code,)).fetchone():
            raise ValueError('Unknown course')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO enrollments VALUES (?,?)',(actor,code))

    def publish(self, token, code):
        self._authorize(token,'publish')
        self._check(code)
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO courses VALUES (?)',(code,))

if __name__ == '__main__':
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as folder:
        app = Portal(Path(folder)/'registration.db')
        try:
            accounts = app.seed()
            alice, ben, jo = (app.login(n,accounts[n]) for n in ('alice','ben','jo'))
            app.publish(jo,'SE303')
            app.enroll(alice,'alice','SE303')
            print('Registrar published SE303. Alice enrolled.')
            for label, token in [('Alice',alice),('Ben',ben),('Registrar',jo)]:
                try:
                    print(label, 'reading Alice:', app.schedule(token,'alice'))
                except PermissionError as e:
                    print(label, 'reading Alice:', e)
            app.logout(alice)
            print('Authorization log (actor, action, decision)')
            for r in app.db.execute("SELECT actor,action,outcome FROM audit WHERE action != 'login'"):
                print(*r)
        finally:
            app.db.close()

