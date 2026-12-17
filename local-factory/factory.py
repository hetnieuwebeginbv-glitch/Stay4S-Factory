"""Stay4S Factory • local single-worker edition."""
import json
import os
import re
import sqlite3
import threading
import time
import urllib.request
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "tasks.sqlite3"
MODEL = os.getenv("FACTORY_MODEL", "huihui_ai/qwen3-abliterated:4b")
HOST = "127.0.0.1:4788"


def query(sql, *args):
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(sql, args)]


def init():
    query("""CREATE TABLE IF NOT EXISTS jobs(
        id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
        mode TEXT, model TEXT, input TEXT, status TEXT DEFAULT 'Wacht',
        result TEXT DEFAULT '', attempts INTEGER DEFAULT 0)""")
    query("UPDATE jobs SET status='Wacht' WHERE status='Bezig'")


def submit(mode, source):
    if mode not in ('rapport', 'ai') or not isinstance(source, str) or not 1 <= len(source.strip()) <= 16000:
        raise ValueError("Kies een taak en vul 1 tot 16.000 tekens in.")
    return query("INSERT INTO jobs(mode,model,input) VALUES(?,?,?) RETURNING id",
                 mode, MODEL if mode == 'ai' else 'Regelcontrole', source.strip())[0]


def report(source):
    lines = source.splitlines()
    hits = [(i, s) for i, s in enumerate(lines, 1)
            if re.search(r'\b(error|fatal|failed|warn(?:ing)?|fout|waarschuwing)\b', s, re.I)]
    return (f"# Spectre • lograpport\n\n{len(lines)} regels onderzocht, {len(hits)} met een fout- of waarschuwingswoord.\n"
            + "\n".join(f"\nRegel {i} | {s}" for i, s in hits)
            + "\n\nWoordenfilter. Controleer de context van elke treffer.")


def ask(model, prompt):
    data = json.dumps(dict(model=model, prompt=prompt, stream=False, format="json",
                           options=dict(temperature=0, num_predict=2048))).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data,
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as response:
        payload = json.load(response)
    if not payload.get("done") or payload.get("done_reason") == "length":
        raise ValueError("Onvolledig modelantwoord")
    return json.loads(payload["response"])


def draft(model, source):
    prompt = ('Voer deze schrijf- of analysetaak uit in het Nederlands. Je hebt geen tools. '
              'Geef JSON met drie niet-lege tekstvelden plan, resultaat en controle. '
              'Noem bij controle wat de gebruiker nog moet verifiëren. Opdracht: ' + source)
    for attempt in range(2):
        try:
            obj = ask(model, prompt)
            keys = ('plan', 'resultaat', 'controle')
            if isinstance(obj, dict) and all(isinstance(obj.get(k), str) and obj[k].strip() for k in keys):
                return "\n\n".join(f"## {k.title()}\n{obj[k]}" for k in keys)
        except ValueError:
            pass
        prompt += '\nHerstel het formaat. Gebruik {"plan":"…","resultaat":"…","controle":"…"}'
    raise ValueError("Model leverde tweemaal geen geldig rapport.")


def step():
    rows = query("""UPDATE jobs SET status='Bezig', attempts=attempts+1
        WHERE id=(SELECT min(id) FROM jobs WHERE status='Wacht') RETURNING *""")
    if not rows:
        return False
    job = rows[0]
    try:
        if job['mode'] == 'rapport':
            result, state = report(job['input']), 'Klaar'
        else:
            result, state = draft(job['model'], job['input']), 'Concept'
    except Exception as exc:
        result, state = f"{exc} — Controleer Ollama en de modelnaam voor AI-taken.", 'Fout'
    query("UPDATE jobs SET status=?,result=? WHERE id=?", state, result, job['id'])
    return True


def worker():
    while True:
        if not step():
            time.sleep(.5)


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, code=200, html=False):
        data = (body if html else json.dumps(body)).encode()
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.reply({}, 403)
        if self.path == '/':
            return self.reply((ROOT / "index.html").read_text(encoding="utf-8"), html=True)
        if self.path == '/jobs':
            return self.reply(query("SELECT * FROM jobs ORDER BY id DESC LIMIT 100"))
        self.reply({}, 404)

    def do_POST(self):
        if (self.headers.get("Host") != HOST or self.headers.get("Origin") != "http://" + HOST
                or self.headers.get("Content-Type") != "application/json"):
            return self.reply({}, 403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 100000:
                raise ValueError("Ongeldige grootte")
            body = json.loads(self.rfile.read(size))
            if self.path == '/jobs':
                return self.reply(submit(body['mode'], body['input']), 201)
            if self.path == '/retry':
                return self.reply(query("UPDATE jobs SET status='Wacht',result='' WHERE id=? AND status='Fout' RETURNING id", int(body['id'])))
            self.reply({}, 404)
        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            self.reply(str(exc), 400)


if __name__ == '__main__':
    os.umask(0o077)
    server = ThreadingHTTPServer(('127.0.0.1', 4788), Handler)
    init()
    threading.Thread(target=worker, daemon=True).start()
    print("http://" + HOST, flush=True)
    server.serve_forever()
