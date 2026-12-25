"""Separate clean snapshot worker, SQLite only."""
from common import protocol,sys,json,pack
import sqlite3

def groups(rows):
    db=sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE clean (x REAL NOT NULL,g TEXT NOT NULL)')
        db.executemany('INSERT INTO clean VALUES (?,?)',rows)
        def table(step):
            return db.execute('SELECT CAST(x/? AS INT)*? AS lo,g,count(*) FROM clean GROUP BY lo,g ORDER BY lo,g',(step,step)).fetchall()
        return dict(coarse=table(1),fine=table(.5))
    finally:
        db.close()
if __name__=='__main__':
    sys.stdout.buffer.write(pack([groups(rows) for rows in json.load(sys.stdin)]))
