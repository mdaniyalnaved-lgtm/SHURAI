from __future__ import annotations
import sqlite3, json, threading, time, datetime
from pathlib import Path
from contextlib import contextmanager

class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, title TEXT, status TEXT, at REAL);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, task TEXT, kind TEXT, detail TEXT, at REAL);
            CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, text TEXT, at REAL);
            CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, text TEXT, due REAL, state TEXT);
            CREATE TABLE IF NOT EXISTS usage(id INTEGER PRIMARY KEY, month TEXT, model TEXT, usd REAL, tokens_in INTEGER, tokens_out INTEGER);
            CREATE TABLE IF NOT EXISTS workflows(name TEXT PRIMARY KEY, steps TEXT);
            CREATE TABLE IF NOT EXISTS undo(id TEXT PRIMARY KEY, root TEXT, payload TEXT, state TEXT);
            UPDATE tasks SET status='interrupted' WHERE status IN ('running','approval','queued');
            """)
    @contextmanager
    def db(self):
        with self.lock:
            conn=sqlite3.connect(self.path, timeout=5)
            conn.row_factory=sqlite3.Row
            try:
                yield conn
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
            finally:
                conn.close()

    def query(self, query, args=()):
        with self.db() as db:
            return [dict(r) for r in db.execute(query, args)]
    def task(self, id, title, status="running"):
        with self.db() as db:
            db.execute("INSERT INTO tasks VALUES(?,?,?,?)", (id,title[:120],status,time.time()))
    def status(self,id,status):
        with self.db() as db: db.execute("UPDATE tasks SET status=? WHERE id=?", (status,id))
    def event(self, task, kind, detail):
        with self.db() as db:
            db.execute("INSERT INTO events(task,kind,detail,at) VALUES(?,?,?,?)",(task,kind,detail[:160],time.time()))
    def tasks(self): return self.query("SELECT * FROM tasks ORDER BY at DESC LIMIT 100")
    def events(self): return self.query("SELECT * FROM events ORDER BY id DESC LIMIT 200")
    def memories(self): return self.query("SELECT * FROM memory ORDER BY id DESC LIMIT 500")
    def remember(self,text):
        if not text.strip() or len(text)>2000: raise ValueError("Memory must be 1–2000 characters.")
        with self.db() as db: db.execute("INSERT INTO memory(text,at) VALUES(?,?)",(text.strip(),time.time()))
    def edit_memory(self,id,text):
        if not text.strip() or len(text)>2000: raise ValueError("Memory must be 1–2000 characters.")
        with self.db() as db: db.execute("UPDATE memory SET text=? WHERE id=?",(text.strip(),id))
    def forget(self,id):
        with self.db() as db: db.execute("DELETE FROM memory WHERE id=?",(id,))
    def reminder(self,text,minutes):
        if not text.strip() or len(text)>500 or type(minutes) is not int or not 1<=minutes<=525600:
            raise ValueError("Invalid reminder.")
        with self.db() as db:
            cur=db.execute("INSERT INTO reminders(text,due,state) VALUES(?,?,'pending')",(text,time.time()+minutes*60))
            return cur.lastrowid
    def reminders(self): return self.query("SELECT * FROM reminders ORDER BY due DESC LIMIT 500")
    def cancel_reminder(self,id):
        with self.db() as db: db.execute("UPDATE reminders SET state='cancelled' WHERE id=? AND state='pending'",(id,))
    def due(self):
        with self.db() as db:
            rows=[dict(r) for r in db.execute("SELECT * FROM reminders WHERE state='pending' AND due<=?",(time.time(),))]
            db.executemany("UPDATE reminders SET state='notified' WHERE id=?",[(r["id"],) for r in rows])
            return rows
    def spent(self):
        month=datetime.date.today().strftime("%Y-%m")
        return self.query("SELECT COALESCE(SUM(usd),0) AS total FROM usage WHERE month=?",(month,))[0]["total"]
    def reserve(self,model,usd,limit):
        month=datetime.date.today().strftime("%Y-%m")
        with self.db() as db:
            total=db.execute("SELECT COALESCE(SUM(usd),0) FROM usage WHERE month=?",(month,)).fetchone()[0]
            if total+usd>limit: raise RuntimeError("Local monthly API budget would be exceeded.")
            return db.execute("INSERT INTO usage(month,model,usd,tokens_in,tokens_out) VALUES(?,?,?,?,?)",(month,model,usd,0,0)).lastrowid
    def settle(self,id,usd,ti,to):
        with self.db() as db: db.execute("UPDATE usage SET usd=?,tokens_in=?,tokens_out=? WHERE id=?",(usd,ti,to,id))
    def save_undo(self,id,root,payload,state="ready"):
        with self.db() as db: db.execute("INSERT OR REPLACE INTO undo VALUES(?,?,?,?)",(id,root,json.dumps(payload),state))
    def undo_row(self,id):
        rows=self.query("SELECT * FROM undo WHERE id=?",(id,))
        return rows[0] if rows else None
    def undo_state(self,id,state):
        with self.db() as db: db.execute("UPDATE undo SET state=? WHERE id=?",(state,id))
