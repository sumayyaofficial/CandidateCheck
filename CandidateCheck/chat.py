"""A single working profile. Only explicit confirmation writes its values."""
import re
import secrets
from checks import check
from model import predict
from store import FIELDS, seed, read, save

LABEL = dict(name="Full name",email="Email address",phone="Phone number",address="Postal address")
HINT = dict(name="Enter your name as it should appear on your record.",
            email="Use an email like name@example.com.",
            phone="Enter a 10-digit Indian mobile number. The +91 prefix is optional.",
            address="Enter your street or locality, city and state, followed by a six-digit PIN code.")
ASK = dict(name="What’s your full name?",email="What’s your email address?",
           phone="What’s your mobile number?", address="What’s your postal address?")
OPENING = "Your details are saved. Let’s begin the HR interview. Could you introduce yourself and tell me about a project you enjoyed?"

def validate(values):
    return {k:check(k,values[k]) for k in FIELDS}

class Chat:
    def __init__(self, db):
        self.db, self.sid = db, secrets.token_hex(16)
        seed(db,self.sid)
        self.values = dict.fromkeys(FIELDS,"")
        self.history = []
        self.draft = {}
        self.paused = False
        self.reviewed = False
        self.say("Welcome! You can fill in the form or reply here. I’ll check each detail as you go.")
        self.ask()

    def report(self):
        stored = read(self.db,self.sid)
        result = {}
        for k,(s,r) in validate(self.values).items():
            v = self.values[k]
            if stored[k] == (v,1):
                s,r = "Confirmed","Saved"
            result[k] = (v,s,r)
        return result

    @property
    def field(self):
        return next((k for k,(_,s,_) in self.report().items() if s not in ("Valid","Confirmed","Unusual")),None)

    def say(self,text):
        self.history.append(("assistant",text))

    def ask(self,prefix=""):
        k = self.field
        if k:
            status,reason = check(k,self.values[k])
            self.say(prefix+ASK[k]+(" "+reason+"." if self.values[k] else ""))
        else:
            self.review()

    def review(self):
        self.reviewed = True
        self.paused = False
        if self.field:
            self.ask("Check the highlighted fields. ")
            return
        saved = read(self.db,self.sid)
        self.draft = {k:v for k,v in self.values.items() if saved[k]!=(v,1)}
        if not self.draft:
            self.say("All details are already saved.")
            return
        lines = ["Review the following details before saving."]
        for k,v in self.draft.items():
            status,reason = check(k,v)
            lines.append(f"{LABEL[k]} · {v}"+(" — "+reason if status=="Unusual" else ""))
        self.say("\n".join(lines)+"\nAre these details correct? Reply Yes to save or No to edit.")

    def reply(self,text):
        text = text.strip()
        if not text:
            return
        self.history.append(("user",text))
        cmd = text.lower().rstrip(".!")
        if self.draft:
            if cmd in {"yes","confirm","yes please"}:
                if self.field or any(self.values[k]!=v for k,v in self.draft.items()):
                    self.draft = {}
                    self.say("Your entries changed. Review them again before saving.")
                    return
                save(self.db,self.sid,self.draft)
                self.draft = {}
                self.say(OPENING)
            elif cmd in {"no","cancel","edit"}:
                self.draft = {}
                self.say("Nothing was saved. Edit the form or send a replacement with its field name, such as “email: name@example.com”.")
            else:
                self.say("Reply Yes to confirm or No to edit.")
            return
        if self.paused:
            if cmd=="resume":
                self.paused=False
                self.ask()
            else:
                self.say("Type Resume to continue.")
            return

        k = self.field
        explicit = re.match(r"^(name|phone|email|address)\s*:\s*(.+)",text,re.I)
        emails = re.findall(r"[^\s,;]+@[^\s,;]+",text)
        phones = re.findall(r"(?<!\w)(?:\+91[ -]?)?[0-9](?:[ -]?[0-9]){9,}(?!\w)",re.sub(r"\S+@\S+","",text))
        label,_ = predict(text)
        if explicit:
            updates={explicit[1].lower():explicit[2].strip()}
        elif len(emails)>1 or len(phones)>1:
            self.say("Please send just one value per field.")
            return
        elif emails or phones:
            updates={}
            if emails:
                updates["email"]=emails[0].rstrip(".")
            if phones:
                updates["phone"]=phones[0]
        elif cmd in {"skip","pause"} or label=="defer":
            self.paused=True
            self.say("Chat paused. Type Resume when you’re ready.")
            return
        elif cmd=="review" or not k:
            self.review()
            return
        elif label=="repeat" or cmd=="repeat":
            self.say(ASK[k])
            return
        elif label=="help" or cmd=="help":
            self.say(HINT[k])
            return
        elif cmd in {"yes","no","ok","confirm","resume","cancel"} or "?" in text:
            self.say(ASK[k])
            return
        else:
            updates={k:re.sub(r"^(my (name|address) is|i live at|i am)\s+","",text,flags=re.I)}
        self.values.update(updates)
        self.ask()
