"""Single-user HR interview workspace. Run python3 app.py."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from html import escape
import errno
import secrets
import webbrowser
import json
from chat import Chat, LABEL, validate
from store import FIELDS, connect

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe()
PORT = 8766
HOST = f"127.0.0.1:{PORT}"

ICONS = {
    "name":"M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M14 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M16 11l2 2 4-5",
    "email":"M3 5h18v14H3z M3 6l9 7 9-7",
    "phone":"M6 3h3l2 5-3 2q2 4 6 6l2-3 5 2v3q0 3-3 3C11 21 3 13 3 6q0-3 3-3Z",
    "address":"M12 22Q4 14 4 10a8 8 0 1 1 16 0q0 4-8 12Z M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
    "chat":"M21 12a9 9 0 0 1-13 8l-5 1 1-5a9 9 0 1 1 17-4Z M8 10h8 M8 14h5",
    "send":"M3 3l18 9-18 9 3-9Z M6 12h15",
    "plus":"M5 12h14 M12 5v14",
    "arrow":"M4 12h16 M14 6l6 6-6 6"
}
def icon(key):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="{ICONS[key]}"/></svg>'

def render(c):
    fields = []
    placeholders = ["Enter full name","Enter email address","Enter mobile number","Street or locality, city, state and PIN code"]
    for k,hint in zip(FIELDS,placeholders):
        attrs = f'id="{k}" name="{k}" maxlength="400" placeholder="{hint}" aria-describedby="{k}-hint"'
        if c.draft:
            attrs += " readonly"
        value = escape(c.values[k])
        control = (f'<textarea rows="2" {attrs}>{value}</textarea>' if k=="address" else
                   f'<input {attrs} type="{dict(name="text",email="email",phone="tel")[k]}" value="{value}">')
        fields.append(f"""<section id="row-{k}">
        <div class="between"><label for="{k}">{LABEL[k]}</label>
        <small id="{k}-state" aria-live="polite"></small></div>
        <div class="control">{icon(k)}{control}</div>
        <div class="hint" id="{k}-hint"></div></section>""")
    trail = "".join(f'<p><b>{LABEL[k]}</b> · {stamp[11:19]} UTC<br>{escape(old or "—")} → {escape(new)}</p>'
        for k,old,new,stamp in c.db.execute("SELECT field,old,new,stamp FROM audit WHERE session=? ORDER BY rowid DESC",(c.sid,)))
    messages = "".join(f'<div class="{role}">{escape(msg)}</div>' for role,msg in c.history)
    options = ["Yes","No"] if c.draft else ["Resume"] if c.paused else ["Help","Repeat","Pause"]
    buttons = "".join(f'<button name="quick" value="{x}">{x}</button>' for x in options)
    action = ('<button name="quick" value="No" class="outline">Edit details</button><button name="quick" value="Yes">Confirm &amp; save</button>'
              if c.draft else f'<button name="action" value="review">Review details {icon("arrow")}</button>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Candidate Check · Recruitment</title><style>{(ROOT/'style.css').read_text()}</style></head>
    <body><form method="post" novalidate autocomplete="off">
    <input type="hidden" name="token" value="{TOKEN}">
    <input type="hidden" name="turn" value="{c.sid}-{len(c.history)}">
    <button name="action" value="send" hidden>Send reply</button>
    <header><div class="wrap between"><div class="brand"><i>{icon('name')}</i>Candidate Check
    <span>Recruitment</span></div><button name="action" value="new" class="outline" id="fresh">{icon('plus')}New candidate</button></div></header>
    <main class="wrap"><div class="intro"><h1>Candidate verification</h1>
    <p>Enter details in the form or chat with the assistant. Review each entry before saving.</p></div>
    <div class="grid"><article><div class="between"><h2>Candidate details</h2><b id="count">0 of 4 valid</b></div>
    <div class="meter"><div id="bar"></div></div>
    {''.join(fields)}
    <div class="actions">{action}</div>
    <details><summary>Correction history</summary>{trail or '<p>No changes saved yet.</p>'}</details></article>
    <aside><div class="top"><i>{icon('chat')}</i><div><h2>Interview assistant</h2><span>● &nbsp;{'Paused' if c.paused else 'Available'}</span></div></div>
    <div id="thread" role="log">{messages}</div>
    <div class="composer"><div class="chips">{buttons}</div>
    <div class="reply"><input id="message" name="message" maxlength="400" placeholder="Type your reply…" aria-label="Reply to assistant">
    <button name="action" value="send" aria-label="Send reply">{icon('send')}</button></div></div></aside></div>
    <footer>Local workspace · Format checks only · Use fictional candidate data</footer>
    </main></form><script>const reviewed={json.dumps(c.reviewed)}, saved={json.dumps([k for k,(_,s,_) in c.report().items() if s=="Confirmed"])};
    {(ROOT/'form.js').read_text()}</script></body></html>"""

class LocalServer(HTTPServer):
    def get_request(self):
        client, address = super().get_request()
        # An idle browser connection should not block all other requests.
        client.settimeout(2)
        return client, address

def start_server():
    try:
        return LocalServer(("127.0.0.1", PORT), Handler)
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
        print(f"Port {PORT} is busy. Choosing a free local port.")
        return LocalServer(("127.0.0.1", 0), Handler)

class Handler(BaseHTTPRequestHandler):
    def respond(self,body,kind):
        self.send_response(200)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host")!=HOST or self.path!="/":
            return self.send_error(404)
        self.respond(render(self.server.chat).encode(),"text/html")

    def do_POST(self):
        if self.headers.get("Host")!=HOST or self.path not in {"/","/check"}:
            return self.send_error(403)
        size = self.headers.get("Content-Length","")
        if not size.isdigit() or not 0<int(size)<=32768:
            return self.send_error(400)
        data = parse_qs(self.rfile.read(int(size)).decode(errors="replace"),keep_blank_values=True)
        if data.get("token")!=[TOKEN]:
            return self.send_error(403)
        c = self.server.chat
        values={k:data.get(k,[""])[0].strip()[:400] for k in FIELDS}
        if self.path=="/check":
            return self.respond(json.dumps(validate(values)).encode(),"application/json")
        if data.get("turn")==[f"{c.sid}-{len(c.history)}"]:
            action=data.get("action",["send"])[0]
            if action=="new":
                self.server.chat=Chat(c.db)
            elif c.draft:
                c.reply(data.get("quick",data.get("message",[""]))[0][:400])
            else:
                c.values.update(values)
                if action=="review":
                    c.review()
                else:
                    c.reply(data.get("quick",data.get("message",[""]))[0][:400])
        self.send_response(303)
        self.send_header("Location","/")
        self.end_headers()

if __name__=="__main__":
    import sys
    try:
        server = start_server()
    except OSError as error:
        print("Browser mode unavailable:",error)
        from terminal import run
        run()
        sys.exit()
    with server:
        HOST = f"127.0.0.1:{server.server_port}"
        db = connect(ROOT/"demo.sqlite3")
        server.chat = Chat(db)
        print(f"Open http://{HOST}/  •  Ctrl+C to exit",flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(f"http://{HOST}/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            db.close()
