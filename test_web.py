"""Loopback-only integration checks for the synthetic lab."""
import unittest
from http.client import HTTPConnection
from threading import Thread
from urllib.parse import urlencode
from queue import Queue
from web import create_server
from portal import Portal

class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ready=Queue()
        def run():
            try:
                app=Portal()
                accounts=app.seed()
                with create_server(app,0) as server:
                    ready.put((server, accounts))
                    server.serve_forever(poll_interval=0.1)
                app.db.close()
            except Exception as exc:
                ready.put(exc)
        cls.worker=Thread(target=run, daemon=True)
        cls.worker.start()
        info=ready.get(timeout=60)
        if isinstance(info, Exception):
            raise info
        cls.server,cls.accounts=info

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.worker.join(10)

    def visit(self,path="/",data=None,session="",origin=None):
        port=self.server.server_port
        client=HTTPConnection("127.0.0.1",port,timeout=30)
        try:
            headers={"Cookie":session,"Origin":origin or f"http://127.0.0.1:{port}"}
            if data is not None:
                headers["Content-Type"]="application/x-www-form-urlencoded"
            client.request("GET" if data is None else "POST",path,
                           None if data is None else urlencode(data),headers)
            res=client.getresponse()
            self.assertEqual(res.getheader("Cache-Control"),"no-store")
            return res.status,res.read().decode(),res.getheader("Set-Cookie","")
        finally:
            client.close()

    def login(self,name):
        status,body,cookie=self.visit("/login",dict(name=name,password=self.accounts[name]))
        self.assertEqual(status,200)
        self.assertIn("HttpOnly",cookie)
        self.assertIn("SameSite=Strict",cookie)
        self.assertNotIn(self.accounts[name],body)
        return cookie.split(";")[0]

    def test_browser_registration(self):
        self.assertIn("Sign in",self.visit()[1])
        jo=self.login("jo")
        self.assertEqual(self.visit("/publish",dict(code="SE303"),jo)[0],200)
        alice=self.login("alice")
        self.assertEqual(self.visit("/enroll",dict(code="SE303"),alice)[0],200)
        for token in [jo,alice]:
            status,body,_=self.visit("/read",dict(owner="alice"),token)
            self.assertEqual(status,200)
            self.assertIn("schedule · SE303",body)
        ben=self.login("ben")
        status,body,_=self.visit("/read",dict(owner="alice"),ben)
        self.assertEqual(status,403)
        self.assertNotIn("SE303",body)
        self.assertEqual(self.visit("/publish",dict(code="SE505"),ben)[0],403)

    def test_logout_clears_session(self):
        cookie=self.login("alice")
        self.assertIn("Max-Age=0",self.visit("/logout",{},cookie)[2])
        self.assertEqual(self.visit("/read",dict(owner="alice"),cookie)[0],403)

    def test_reject_foreign_origin(self):
        self.assertEqual(self.visit("/logout",{},origin="https://example.invalid")[0],403)

    def test_unknown_path(self):
        self.assertEqual(self.visit("/other")[0],404)

    def test_invalid_input_is_generic(self):
        result=self.visit("/publish",dict(code="bad"),self.login("jo"))
        self.assertEqual(result[0],400)
        self.assertNotIn("Traceback",result[1])

