import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone

class Jobs:
    def __init__(self,path):
        self.path=Path(path)
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS downloads (id INTEGER PRIMARY KEY, source TEXT NOT NULL, destination TEXT NOT NULL UNIQUE, state TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', updated TEXT NOT NULL)")
            db.execute("UPDATE downloads SET state='interrupted' WHERE state='running'")
    def connect(self):
        db=sqlite3.connect(self.path)
        db.row_factory=sqlite3.Row
        return db
    def enqueue(self,source,destination):
        source,destination=str(source),str(destination)
        with closing(self.connect()) as db, db:
            db.execute("INSERT OR IGNORE INTO downloads(source,destination,state,updated) VALUES(?,?,'queued',?)",(source,destination,self.now()))
            row=db.execute("SELECT * FROM downloads WHERE destination=?",(destination,)).fetchone()
            if row["source"]!=source:
                raise ValueError("Destination already belongs to another download")
            return row["id"]
    @staticmethod
    def now():
        return datetime.now(timezone.utc).isoformat()
    def set(self,id,state,note=""):
        if state not in {"queued","running","paused","interrupted","failed","completed"}:
            raise ValueError("Invalid job state")
        with closing(self.connect()) as db, db:
            db.execute("UPDATE downloads SET state=?,note=?,updated=? WHERE id=?",(state,note,self.now(),id))
    def recent(self):
        with closing(self.connect()) as db, db:
            return [dict(r) for r in db.execute("SELECT * FROM downloads ORDER BY id DESC LIMIT 200")]
