#!/usr/bin/env python3
"""Simple self-hosted site + SQLite visit counter. Use durable disk for production."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os, sqlite3, json
ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('VISITS_DB', str(ROOT / 'visits.sqlite3')))
DB.parent.mkdir(parents=True, exist_ok=True)
with sqlite3.connect(DB) as db:
    db.execute('CREATE TABLE IF NOT EXISTS visits (id INTEGER PRIMARY KEY CHECK(id=1), count INTEGER NOT NULL)')
    db.execute('INSERT OR IGNORE INTO visits(id,count) VALUES(1,0)')
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def send_count(self, increment=False):
        try:
            with sqlite3.connect(DB,timeout=10) as db:
                if increment: db.execute('UPDATE visits SET count=count+1 WHERE id=1')
                count=db.execute('SELECT count FROM visits WHERE id=1').fetchone()[0]
            body=json.dumps({'count':count}).encode()
            self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        except sqlite3.Error: self.send_error(503,'Counter unavailable')
    def do_GET(self):
        if self.path.split('?',1)[0]=='/api/visits': return self.send_count()
        # Do not expose database, server code, or hidden files over HTTP.
        path=self.path.split('?',1)[0]
        if path.endswith(('.sqlite3','.sqlite3-journal','.sqlite3-wal','.sqlite3-shm','.py')) or '/.' in path: return self.send_error(404)
        return super().do_GET()
    def do_POST(self):
        if self.path.split('?',1)[0]=='/api/visits': return self.send_count(True)
        self.send_error(404)
if __name__=='__main__':
    port=int(os.environ.get('PORT','8000'));print(f'Hajjah AI listening on {port}',flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
