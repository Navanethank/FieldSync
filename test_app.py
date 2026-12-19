import unittest, tempfile, threading, urllib.request, json
from pathlib import Path
import app
class TestWorkflow(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as tmp:
   old=app.ROOT; app.ROOT=Path(tmp)
   try:
    with app.db() as c:
     c.executescript('CREATE TABLE plan(bdm TEXT,outlet TEXT,day TEXT,PRIMARY KEY(bdm,outlet,day)); CREATE TABLE visit(id INTEGER PRIMARY KEY,bdm TEXT,outlet TEXT,start TEXT,end TEXT,distance REAL,evidence TEXT,answers TEXT,collection REAL,units INTEGER,followup TEXT,accuracy REAL); CREATE TABLE outlet_token(outlet TEXT PRIMARY KEY,token TEXT);')
     c.executemany('INSERT INTO outlet_token VALUES (?,?)',[(k,k+'TEST') for k in app.bycode])
    server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    def get(path):return json.load(urllib.request.urlopen(base+path))
    def post(**x):return json.load(urllib.request.urlopen(urllib.request.Request(base+'/api',data=json.dumps(x).encode(),headers={'Content-Type':'application/json'})))
    try:
     self.assertEqual(sum(len(get('/api?bdm='+b)['outlets']) for b in app.bdms),820)
     b=next(iter(app.bdms)); o=get('/api?bdm='+b)['outlets'][0]; k=o['code']; self.assertEqual(len(o['questions']),5)
     token=get('/api/token?bdm=manager&outlet='+k)['token']; post(bdm=b,outlet=k,action='plan',day='2026-12-19'); post(bdm=b,outlet=k,action='start',token=token,lat=o['lat'],lon=o['lon'],accuracy=10)
     v=get('/api?bdm='+b)['visits'][0]; self.assertEqual(v['evidence'],'Outlet code matched + GPS supported'); post(bdm=b,outlet=k,action='finish',id=v['id'],answers=['Test']*5,collection=10,units=1,followup='Test'); self.assertTrue(get('/api?bdm=manager')['visits'][0]['end'])
     post(bdm=b,outlet=k,action='start',token='WRONG'); self.assertIn('mismatch',get('/api?bdm='+b)['visits'][0]['evidence'])
    finally:server.shutdown();server.server_close()
   finally:app.ROOT=old
if __name__=='__main__':unittest.main()
