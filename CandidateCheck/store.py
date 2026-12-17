import sqlite3
from datetime import datetime, timezone

FIELDS = ("name","email","phone","address")
def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS details(
      session TEXT, field TEXT, value TEXT, confirmed INTEGER, PRIMARY KEY(session,field));
    CREATE TABLE IF NOT EXISTS audit(
      session TEXT, field TEXT, old TEXT, new TEXT, stamp TEXT);
    """)
    return db

def seed(db, sid):
    with db:
        db.executemany("INSERT INTO details VALUES (?,?,?,0)",
                       [(sid,k,"") for k in FIELDS])

def read(db,sid):
    return {k:(v,ok) for k,v,ok in db.execute(
        "SELECT field,value,confirmed FROM details WHERE session=?", (sid,))}

def save(db,sid,changes):
    # A failure rolls back both the correction and its history.
    with db:
        for k,v in changes.items():
            old = read(db,sid)[k][0]
            db.execute("UPDATE details SET value=?,confirmed=1 WHERE session=? AND field=?",
                       (v,sid,k))
            db.execute("INSERT INTO audit VALUES (?,?,?,?,?)",
                       (sid,k,old,v,datetime.now(timezone.utc).isoformat(timespec="seconds")))
