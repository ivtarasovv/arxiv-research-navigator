import json
import secrets
import sqlite3
import uuid
from pathlib import Path
from contextlib import contextmanager
from .settings import dump

class Storage:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, token TEXT NOT NULL, state TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, status TEXT NOT NULL, report TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, content TEXT NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def new_session(self):
        sid, token = uuid.uuid4().hex, secrets.token_urlsafe(32)
        state = {'history':[], 'papers':{}, 'evidence':{}, 'last_report':None, 'last_papers':[]}
        with self.connect() as db:
            db.execute('INSERT INTO sessions VALUES (?,?,?)',(sid,token,dump(state)))
        return {'session_id':sid,'token':token}

    def authorized(self, sid, token):
        with self.connect() as db:
            row = db.execute('SELECT token FROM sessions WHERE id=?',(sid,)).fetchone()
        return bool(row and secrets.compare_digest(row['token'].encode(),token.encode()))

    def load(self, sid):
        with self.connect() as db:
            row = db.execute('SELECT state FROM sessions WHERE id=?',(sid,)).fetchone()
        return json.loads(row['state'])

    def save(self, sid, state):
        with self.connect() as db:
            db.execute('UPDATE sessions SET state=? WHERE id=?',(dump(state),sid))

    def pending(self, sid, report):
        aid = uuid.uuid4().hex
        with self.connect() as db:
            db.execute('INSERT INTO actions VALUES (?,?,?,?)',(aid,sid,'pending',dump(report)))
        return aid

    def confirm(self, sid, aid, approve):
        # Atomic update + report insert, even if an HTTP request is repeated.
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            action = db.execute('SELECT * FROM actions WHERE id=? AND session_id=?',(aid,sid)).fetchone()
            if not action:
                return None
            status = action['status']
            if status == 'pending':
                status = 'executed' if approve else 'rejected'
                if approve:
                    db.execute('INSERT INTO reports VALUES (?,?,?)',(aid,sid,action['report']))
                db.execute('UPDATE actions SET status=? WHERE id=?',(status,aid))
            return {'action_id':aid,'status':status,'report_id':aid if status=='executed' else None}

    def actions(self,sid):
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT id AS action_id,status FROM actions WHERE session_id=? ORDER BY rowid DESC',(sid,))]

    def report(self,sid,rid):
        with self.connect() as db:
            row=db.execute('SELECT content FROM reports WHERE id=? AND session_id=?',(rid,sid)).fetchone()
        return json.loads(row['content']) if row else None
