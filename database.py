import sqlite3,hashlib,json
from datetime import datetime,timezone

def connect(path):
 c=sqlite3.connect(path,timeout=30)
 c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=30000')
 c.executescript('''CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY, name TEXT, sha TEXT UNIQUE, imported TEXT);
 CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY,source_id INTEGER REFERENCES sources(id),code TEXT,supplier TEXT,year INTEGER,month INTEGER,qty TEXT,price TEXT,currency TEXT,unit TEXT,sheet TEXT,cell TEXT,kind TEXT);
 CREATE TABLE IF NOT EXISTS masters(kind TEXT,alias TEXT,canonical TEXT,approved INTEGER,PRIMARY KEY(kind,alias));
 CREATE TABLE IF NOT EXISTS quotes(id INTEGER PRIMARY KEY,source_id INTEGER REFERENCES sources(id),code TEXT,supplier TEXT,price TEXT,currency TEXT,sent_at TEXT,location TEXT,status TEXT DEFAULT 'REVIEW_REQUIRED');
 CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,at TEXT,action TEXT,details TEXT);
 CREATE INDEX IF NOT EXISTS ix_records_code ON records(code);CREATE INDEX IF NOT EXISTS ix_quotes_code ON quotes(code);''')
 return c

def save_source(c,name,blob,records=(),quotes=()):
 sha=hashlib.sha256(blob).hexdigest()
 with c:
  old=c.execute('SELECT id FROM sources WHERE sha=?',(sha,)).fetchone()
  if old:return old[0],False
  sid=c.execute('INSERT INTO sources(name,sha,imported) VALUES(?,?,?)',(name,sha,datetime.now(timezone.utc).isoformat())).lastrowid
  c.executemany('INSERT INTO records(source_id,code,supplier,year,month,qty,price,currency,unit,sheet,cell,kind) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',[(sid,r.get('code'),r.get('supplier'),r.get('year'),r.get('month'),r.get('qty'),r.get('price'),r.get('currency'),r.get('unit'),r.get('sheet'),r.get('cell'),r.get('kind')) for r in records])
  c.executemany('INSERT INTO quotes(source_id,code,supplier,price,currency,sent_at,location) VALUES(?,?,?,?,?,?,?)',[(sid,q['code'],q.get('supplier'),q['price'],q['currency'],q.get('sent_at'),q.get('location')) for q in quotes])
  c.execute('INSERT INTO audit(at,action,details) VALUES(?,?,?)',(datetime.now(timezone.utc).isoformat(),'IMPORT',json.dumps({'sha':sha,'records':len(records),'quotes':len(quotes)})))
 return sid,True

def master(c,kind,alias,canonical):
 if kind not in ('material','supplier') or not alias or not canonical:raise ValueError('Invalid master mapping')
 with c:c.execute('INSERT INTO masters(kind,alias,canonical,approved) VALUES(?,?,?,1) ON CONFLICT(kind,alias) DO UPDATE SET canonical=excluded.canonical,approved=1',(kind,alias.strip().upper(),canonical.strip().upper()))

def resolve(c,kind,value):
 row=c.execute('SELECT canonical FROM masters WHERE kind=? AND alias=? AND approved=1',(kind,str(value or '').strip().upper())).fetchone()
 return row[0] if row else None

def approve(c,quote_id,approver):
 if not approver.strip():raise ValueError('Approver required')
 with c:
  row=c.execute('SELECT status FROM quotes WHERE id=?',(quote_id,)).fetchone()
  if not row or row[0]!='REVIEW_REQUIRED':raise ValueError('Not pending')
  c.execute("UPDATE quotes SET status='APPROVED' WHERE id=?",(quote_id,))
  c.execute('INSERT INTO audit(at,action,details) VALUES(?,?,?)',(datetime.now(timezone.utc).isoformat(),'APPROVE',json.dumps({'quote':quote_id,'approver':approver})))
