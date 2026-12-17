"""Offline fallback for systems that block local servers."""
from chat import Chat
from store import connect

def run():
    db = connect(":memory:")
    c = Chat(db)
    print("Candidate Check | Local interview | Type exit to quit")
    while True:
        print("  ".join(f"{k}: {s}" for k,(_,s,_) in c.report().items()))
        print(c.history[-1][1])
        if not c.field and not c.draft and all(s=="Confirmed" for _,s,_ in c.report().values()):
            break
        text = input("> ")
        if text.lower()=="exit":
            break
        c.reply(text)
    db.close()

if __name__=="__main__":
    run()
