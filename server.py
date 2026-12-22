#!/usr/bin/env python3
"""Challenge Zone server: serves index.html and stores data in one SQLite file.

    python3 server.py

Needs nothing but Python 3. Settings are environment variables:
    PORT (8000)   HOST (127.0.0.1; use 0.0.0.0 to let other computers connect)
    CZ_DB (challenge-zone.db next to this file)
    TEACHER_PASSWORD (otherwise a random one is made, saved, and printed at startup)
"""
import hmac, json, os, re, secrets, sqlite3, time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get('CZ_DB', os.path.join(HERE, 'challenge-zone.db'))
R_COLS = ['time', 'student', 'qid', 'kind', 'attempt', 'value', 'correct', 'rating', 'explanation']


def kv(c, k):
    row = c.execute('select v from kv where k=?', (k,)).fetchone()
    return row and row[0]


def password(c):
    return os.environ.get('TEACHER_PASSWORD') or kv(c, 'password')


def init():
    with closing(sqlite3.connect(DB)) as c, c:
        c.execute('create table if not exists kv (k text primary key, v text)')
        c.execute(f'create table if not exists responses (id integer primary key, {", ".join(R_COLS)})')
        c.execute('create table if not exists images (id text primary key, data text)')
        if not kv(c, 'password'):
            c.execute('insert into kv values (?, ?)', ('password', secrets.token_urlsafe(9)))
        return password(c)


def text(v, limit):
    return str('' if v is None else v)[:limit]


def api(op, a):
    with closing(sqlite3.connect(DB, timeout=10)) as c, c:
        teacher = hmac.compare_digest(text(a.get('password'), 200).encode(), password(c).encode())
        quiz = json.loads(kv(c, 'quiz') or 'null')
        if op == 'get':
            rows = [dict(zip(R_COLS, r)) for r in c.execute(f'select {", ".join(R_COLS)} from responses order by id')]
            if not teacher:  # students see the class's results, but only their own name
                for r in rows:
                    if r['student'] != a.get('student'):
                        r['student'] = ''
            return {'quiz': quiz, 'responses': rows, 'teacher': teacher}
        if op == 'add':
            r = a.get('row') or {}
            student = text(r.get('student'), 80).strip()
            roster = [n.strip() for n in (quiz or {}).get('roster', '').splitlines() if n.strip()]
            if not student or (roster and student not in roster):
                raise ValueError('Unknown student')
            if r.get('kind') not in ('answer', 'rating'):
                raise ValueError('Bad kind')
            c.execute(f'insert into responses ({", ".join(R_COLS)}) values (?,?,?,?,?,?,?,?,?)', (
                time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), student, text(r.get('qid'), 80), r['kind'],
                int(r.get('attempt') or 0), text(r.get('value'), 2000), 1 if r.get('correct') else 0,
                max(1, min(5, int(r.get('rating') or 0))), text(r.get('explanation'), 5000)))
            return {'ok': True}
        if op == 'setQuiz':
            if not teacher:
                raise PermissionError('Teacher password needed')
            q = a.get('quiz')
            if not isinstance(q, dict) or not isinstance(q.get('questions'), list):
                raise ValueError('Bad quiz')
            c.execute('insert or replace into kv values (?, ?)', ('quiz', json.dumps(q)))
            return {'ok': True}
        if op == 'addImage':
            if not teacher:
                raise PermissionError('Teacher password needed')
            data = text(a.get('data'), 500_001)
            if len(data) > 500_000 or not re.fullmatch(r'data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+', data):
                raise ValueError('Not a picture, or too big')
            new = secrets.token_hex(8)
            c.execute('insert into images values (?, ?)', (new, data))
            return {'id': new}
        if op == 'image':
            row = c.execute('select data from images where id=?', (text(a.get('id'), 80),)).fetchone()
            return {'data': row and row[0]}
        raise ValueError('Unknown op')


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype='application/json'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split('?')[0]
        if path.rstrip('/').endswith('/api'):
            self.reply(200, b'{"ok": true}')  # lets index.html know a server is here
        elif path.endswith('/') or path.endswith('/index.html'):
            with open(os.path.join(HERE, 'index.html'), 'rb') as f:
                self.reply(200, f.read(), 'text/html; charset=utf-8')
        else:
            self.reply(404, b'Not found', 'text/plain')

    def do_POST(self):
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if n > 1_000_000:
                raise ValueError('Too big')
            req = json.loads(self.rfile.read(n))
            code, out = 200, api(req.get('op'), req.get('args') or {})
        except PermissionError as e:
            code, out = 403, {'error': str(e)}
        except (ValueError, TypeError, AttributeError, KeyError) as e:
            code, out = 400, {'error': str(e)}
        self.reply(code, json.dumps(out).encode())


if __name__ == '__main__':
    pw = init()
    host, port = os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', 8000))
    print(f'Challenge Zone: http://{host}:{port}/\nTeacher password: {pw}\nData file: {DB}', flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
