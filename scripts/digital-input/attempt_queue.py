"""Checkpoint transaccional del trabajador digital."""
import json
from pathlib import Path
import re
import sqlite3


class Queue:
    def __init__(self, filename):
        self.db = sqlite3.connect(filename)
        self.db.execute('PRAGMA synchronous=FULL')
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, system TEXT NOT NULL, core TEXT NOT NULL,
                state TEXT NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS attempts(
                id INTEGER PRIMARY KEY, job TEXT NOT NULL, session TEXT NOT NULL,
                state TEXT NOT NULL, started TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                ended TEXT, proof TEXT, reason TEXT)''')

    def recover(self, root):
        rows = self.db.execute("""SELECT attempts.id, job, session, system, core FROM attempts
                                  JOIN jobs ON jobs.id=attempts.job WHERE attempts.state='RUNNING'""").fetchall()
        for attempt, job, session, system, core in rows:
            state, reason, proof = 'INTERRUPTED','PROCESO_INTERRUMPIDO',None
            if re.fullmatch(r'sesion_[0-9]+',session) and re.fullmatch(r'[a-f0-9]{15}',job):
                path = root/session/job/'resultado.json'
                try:
                    info = path.lstat()
                    if path.resolve(strict=True)==path and not info.st_uid and not info.st_mode&0o022:
                        data = json.loads(path.read_bytes())
                        outcome = data['estado']
                        certified = data.get('arranque') and data.get('AV') and data.get('restauracion') and data.get('regreso_es')
                        if (data.get('id'),data.get('system'),data.get('core'))==(job,system,core) and (
                              outcome in ('NEEDS_REPAIR','SAFETY_BLOCKED') or (outcome=='CERTIFIED' and certified)):
                            state, reason, proof = outcome,data.get('motivo'),str(path)
                except (FileNotFoundError,ValueError,KeyError):
                    pass
            with self.db:
                self.db.execute("UPDATE jobs SET state=?, updated=CURRENT_TIMESTAMP WHERE id=?",(state,job))
                self.db.execute("""UPDATE attempts SET state=?, ended=CURRENT_TIMESTAMP, proof=?,
                                   reason=? WHERE id=?""",(state,proof,reason,attempt))

    def ready(self, game):
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO jobs(id,system,core,state) VALUES(?,?,?,'READY')",
                            (game.key,game.system,game.core))
        row = self.db.execute('SELECT state FROM jobs WHERE id=?',(game.key,)).fetchone()
        return row[0] in ('READY','INTERRUPTED')

    def start(self, game, session):
        with self.db:
            count = self.db.execute("""UPDATE jobs SET state='RUNNING', updated=CURRENT_TIMESTAMP
                                    WHERE id=? AND state IN ('READY','INTERRUPTED')""",(game.key,))
            if count.rowcount != 1:
                raise RuntimeError('TRABAJO_DUPLICADO')
            return self.db.execute("INSERT INTO attempts(job,session,state) VALUES(?,?,'RUNNING')",
                                   (game.key,session)).lastrowid

    def finish(self, game, attempt, state, proof, reason):
        if state not in ('CERTIFIED','SAFETY_BLOCKED','NEEDS_REPAIR','INTERRUPTED'):
            raise ValueError(state)
        with self.db:
            updated = self.db.execute("""UPDATE attempts SET state=?, ended=CURRENT_TIMESTAMP,
                                      proof=?, reason=? WHERE id=? AND job=? AND state='RUNNING'""",
                                      (state,proof,reason,attempt,game.key))
            if updated.rowcount != 1:
                raise RuntimeError('INTENTO_DESCONOCIDO')
            self.db.execute("UPDATE jobs SET state=?, updated=CURRENT_TIMESTAMP WHERE id=?",
                            (state,game.key))

    def close(self):
        self.db.close()

