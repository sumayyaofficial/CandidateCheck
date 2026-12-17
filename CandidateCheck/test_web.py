"""Exercise requests locally without opening a network port."""
import io
import json
import unittest
from types import SimpleNamespace
from urllib.parse import urlencode
from app import HOST, TOKEN, Handler
from chat import Chat
from store import connect, read

VALID = dict(name="A. Joseph", email="candidate@example.com",phone="9876543210",address="Rose Lane, Kochi, Kerala 682024")

class Request:
    def __init__(self, raw):
        self.raw = raw
        self.output = b""

    def makefile(self,*args):
        return io.BytesIO(self.raw)

    def sendall(self, data):
        self.output += data

class FormTest(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.server = SimpleNamespace(chat=Chat(self.db))

    def call(self,path="/",**fields):
        c=self.server.chat
        method="POST" if fields else "GET"
        if fields:
            fields.setdefault("token",TOKEN)
            fields.setdefault("turn",f"{c.sid}-{len(c.history)}")
        body = urlencode(fields)
        req = Request(f"{method} {path} HTTP/1.1\r\nHost: {HOST}\r\nContent-Length: {len(body)}\r\n\r\n{body}".encode())
        Handler(req,("127.0.0.1",1),self.server)
        return req.output.decode()

    def test_empty(self):
        html=self.call()
        for part in ("Proposal example","Rahul","New demo","<select"):
            self.assertNotIn(part,html)
        for k in VALID:
            self.assertIn(f'id="{k}"',html)
        self.assertIn("403",self.call(token="bad"))

    def test_check(self):
        raw=self.call("/check",**dict(VALID,email="bad"))
        result=json.loads(raw.split("\r\n\r\n")[1])
        self.assertEqual(result["email"][0],"Invalid")
        self.assertEqual(result["phone"][0],"Valid")
        self.assertFalse(any(self.server.chat.values.values()))

    def test_invalid(self):
        self.call(action="review",**dict(VALID,name="<script>"))
        self.assertFalse(self.server.chat.draft)
        self.assertIn("&lt;script&gt;",self.call())
        self.assertEqual(self.db.execute("SELECT count(*) FROM audit").fetchone()[0],0)

    def test_confirm_and_edit(self):
        c=self.server.chat
        self.call(action="review",**VALID)
        self.assertEqual(c.draft,VALID)
        self.assertEqual(read(self.db,c.sid)["name"][0],"")
        self.call(quick="No")
        self.assertEqual(read(self.db,c.sid)["name"][0],"")
        self.call(action="review",**VALID)
        old_turn=f"{c.sid}-{len(c.history)}"
        self.call(quick="Yes")
        self.call(quick="Yes",turn=old_turn)
        self.assertEqual(self.db.execute("SELECT count(*) FROM audit").fetchone()[0],4)
        self.call(action="review",**dict(VALID,name="Maya"))
        self.call(quick="Yes")
        self.assertEqual(read(self.db,c.sid)["name"],("Maya",1))
        self.call(action="new")
        self.assertFalse(any(self.server.chat.values.values()))
        self.assertNotEqual(c.sid,self.server.chat.sid)

    def test_combined(self):
        self.call(name="A. Joseph",message="My email is candidate@example.com and phone is 9876543210")
        self.assertEqual(self.server.chat.field,"address")
        self.assertEqual(self.server.chat.values["name"],"A. Joseph")
