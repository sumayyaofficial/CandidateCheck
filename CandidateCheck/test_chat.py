import unittest
from chat import Chat, OPENING
from store import connect, read, save
from checks import check, distance
from model import predict

class Tests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.c = Chat(self.db)

    def audit(self):
        return self.db.execute("SELECT * FROM audit").fetchall()

    def test_full_chat(self):
        c=self.c
        self.assertEqual(c.field,"name")
        c.reply("സുമയ്യ")
        c.reply("My email is test@example.com and phone is 9876543210")
        self.assertEqual(c.field,"address")
        c.reply("Kochi")
        self.assertFalse(c.draft)
        c.reply("Rose Lane, Kochi, Kerala 682024")
        c.reply("yes but change it")
        self.assertFalse(self.audit())
        c.reply("yes")
        self.assertIn(OPENING,c.history[-1][1])
        self.assertEqual(len(self.audit()),4)

    def test_typo(self):
        c=self.c
        for value in ["Maya","maya@gmal.com","9123456780","Rose Lane, Kochi, Kerala 682024"]:
            c.reply(value)
        self.assertIn("Similar to",c.history[-1][1])
        c.reply("no")
        self.assertFalse(self.audit())
        c.reply("email: maya@example.org")
        c.reply("yes")
        self.assertEqual(read(self.db,c.sid)["email"],("maya@example.org",1))

    def test_pause(self):
        self.c.reply("skip")
        self.assertTrue(self.c.paused)
        self.c.reply("resume")
        self.assertFalse(self.c.paused)

    def test_model(self):
        for text,label in [("repeat please","repeat"),("show example","help"),
                           ("i forgot","defer"),("xyz","unknown")]:
            self.assertEqual(predict(text)[0],label)

    def test_rules(self):
        self.assertEqual(distance("gmal.com","gmail.com"),1)
        for f,v,s in [("name","സുമയ്യ","Valid"),("phone","+91 98765 43210","Valid"),
                      ("phone","98765432101","Invalid"),("email","a..b@x.com","Invalid"),
                      ("email","a@gmial.com","Unusual"),("address","Kochi","Incomplete")]:
            self.assertEqual(check(f,v)[0],s)

    def test_rollback(self):
        with self.assertRaises(KeyError):
            save(self.db,self.c.sid,{"email":"a@example.org","bad":"oops"})
        self.assertFalse(self.audit())
        self.assertEqual(self.c.field,"name")
        self.assertEqual(read(self.db,self.c.sid)["email"][0],"")

if __name__=="__main__":
    unittest.main()
