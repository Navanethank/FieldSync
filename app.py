import secrets, csv, sqlite3, json, math, datetime as dt, os
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
def rows(name):
    with open(ROOT/'data'/name,encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def town(s):
    s=s.strip().lower(); return {'madras':'chennai','tiruchirappalli':'trichy','tiruchirapalli':'trichy','tiruchirapalli':'trichy','tiruppur':'tirupur','tinnevelly':'tirunelveli','nellai':'tirunelveli','mdu':'madurai','cbe':'coimbatore','tanjore':'thanjavur'}.get(s,s)
def date(s):
    for fmt in ('%Y-%m-%d','%d/%m/%Y','%d-%b-%y','%d-%m-%Y','%d-%b-%Y'):
        try:return dt.datetime.strptime(s.strip(),fmt).date().isoformat()
        except ValueError:pass
    return ''
def num(s):
    try:return float(s)
    except (ValueError,TypeError):return None
B=rows('bdms.csv'); O=rows('outlets.csv'); V=rows('visit-log.csv'); S=rows('billing-monthly.csv')
months=sorted({r['Month'] for r in S}); latest=months[-1]; previous=months[-2]
bycode={r['Outlet Code']:r for r in O}; bdms={r['BDM Code']:r for r in B}; sales={}; visits={}
for r in S:
    k=(r['Outlet Code'],r['Month']); sales[k]=sales.get(k,0)+(num(r['Value']) or 0)
for r in V:
    k=r['Outlet Code']; d=date(r['Visit Date']); visits[k]=max(visits.get(k,''),d)
ref=max(visits.values()); refdate=dt.date.fromisoformat(ref)
def db():
    c=sqlite3.connect(ROOT/'fieldsync.db'); c.row_factory=sqlite3.Row; return c
with db() as c:
    c.executescript('CREATE TABLE IF NOT EXISTS plan(bdm TEXT, outlet TEXT, day TEXT, PRIMARY KEY(bdm,outlet,day)); CREATE TABLE IF NOT EXISTS visit(id INTEGER PRIMARY KEY, bdm TEXT,outlet TEXT,start TEXT,end TEXT,distance REAL,evidence TEXT,answers TEXT,collection REAL,units INTEGER,followup TEXT);')
    c.execute('CREATE TABLE IF NOT EXISTS outlet_token(outlet TEXT PRIMARY KEY, token TEXT NOT NULL UNIQUE)')
    for k in bycode:
        c.execute('INSERT OR IGNORE INTO outlet_token VALUES (?,?)',(k,secrets.token_hex(4).upper()))
    if 'accuracy' not in [r[1] for r in c.execute('PRAGMA table_info(visit)')]:
        c.execute('ALTER TABLE visit ADD COLUMN accuracy REAL')
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def allowed(b,o):return b in bdms and o in bycode and town(bdms[b]['Territory'])==town(bycode[o]['Town'])
def questions(o):
    extra={'Premium Reseller':'Review display and premium model availability','Mobile Specialist':'Review stock gaps and model demand','General Trade':'Discuss local demand and sales barriers','Multi-Yard':'Review stock allocation across counters'}.get(o['Type'],'Discuss stock and sales barriers')
    return ['Review billing versus previous month',extra,'Agree support action','Discuss collection and payment commitment','Confirm next order and follow-up']
def catalog(b):
    result=[]
    with db() as c: new={r['outlet']:r['last'] for r in c.execute('SELECT outlet,max(end) last FROM visit WHERE end IS NOT NULL GROUP BY outlet')}
    for o in O:
        k=o['Outlet Code']
        if b!='manager' and not allowed(b,k):continue
        cur=sales.get((k,latest),0); prev=sales.get((k,previous),0); hist=[sales.get((k,m),0) for m in months]; last=visits.get(k,''); days=(refdate-dt.date.fromisoformat(last)).days if last else 90
        if k in new: days=max(0,(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(new[k])).days); last=new[k][:10]
        decline=max(0,(prev-cur)/prev) if prev else 0; inactive=not cur and not prev; score=round(30*decline+25*inactive+25*min(days/60,1)+20*min(max(hist)/5000000,1))
        result.append(dict(code=k,name=o['Outlet Name'],type=o['Type'],town=o['Town'],status=o['Status'],owner=o['Owner Name'],credit=o['Credit Days'],lat=num(o['Latitude']),lon=num(o['Longitude']),territory=town(o['Town']),current=cur,previous=prev,history=hist,last=last,score=score,inactive=inactive,reason=f'{"No billing in last two months; " if inactive else ""}{"Billing declined; " if decline else ""}{days} days since recorded visit',questions=questions(o)))
    return sorted(result,key=lambda r:(-r['score'],r['code']))
def distance(a,b,c,d):
    p=math.pi/180; h=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2; return 6371000*2*math.asin(min(1,math.sqrt(h)))
class Handler(SimpleHTTPRequestHandler):
    def reply(self,data,status=200):
        self.send_response(status); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(json.dumps(data).encode())
    def do_GET(self):
        u=urlparse(self.path); q=parse_qs(u.query); b=q.get('bdm',['manager'])[0]
        if u.path=='/api/token':
            if b!='manager':return self.reply({'error':'Manager demo workspace only'},403)
            with db() as c:
                r=c.execute('SELECT token FROM outlet_token WHERE outlet=?',(q.get('outlet',[''])[0],)).fetchone()
            return self.reply({'token':r[0]} if r else {'error':'Unknown outlet'},200 if r else 404)
        if u.path=='/api':
            with db() as c:
                p=[dict(r) for r in c.execute('SELECT * FROM plan WHERE bdm=? ORDER BY day',(b,))]; v=[dict(r) for r in c.execute('SELECT * FROM visit WHERE bdm=? OR ?=\'manager\' ORDER BY id DESC',(b,b))]
            return self.reply(dict(bdms=[{'code':r['BDM Code'],'name':r['Name'],'territory':r['Territory'],'normalized':town(r['Territory'])} for r in B],outlets=catalog(b),months=months,reference=ref,plans=p,visits=v,historical=len(V)))
        if u.path=='/':self.path='/index.html'; return super().do_GET()
        return self.send_error(404)
    def do_POST(self):
        try:
            x=json.loads(self.rfile.read(int(self.headers['Content-Length']))); b=x['bdm']; o=x['outlet']; action=x['action']
            if not allowed(b,o):raise ValueError('Outlet outside assigned territory')
            with db() as c:
                if action=='plan':
                    day=dt.date.fromisoformat(x['day']).isoformat(); c.execute('INSERT OR IGNORE INTO plan VALUES(?,?,?)',(b,o,day))
                elif action=='start':
                    if c.execute('SELECT 1 FROM visit WHERE bdm=? AND end IS NULL',(b,)).fetchone():raise ValueError('Finish your open visit first')
                    r=bycode[o]; coords=[num(x.get('lat')),num(x.get('lon')),num(r['Latitude']),num(r['Longitude'])]; dist=distance(*coords) if all(z is not None and math.isfinite(z) for z in coords) and abs(coords[0])<=90 and abs(coords[1])<=180 else None
                    accuracy=num(x.get('accuracy')); near=dist is not None and dist<=100 and accuracy is not None and 0<=accuracy<=100
                    token=str(x.get('token') or '').strip().upper(); expected=c.execute('SELECT token FROM outlet_token WHERE outlet=?',(o,)).fetchone()[0]
                    match=bool(token) and secrets.compare_digest(token,expected)
                    evidence=('Outlet code matched + GPS supported' if near else 'Outlet code matched; GPS needs review') if match else ('GPS supported; outlet identity unverified' if near else 'Insufficient evidence; review required')
                    if token and not match:evidence='Outlet code mismatch; review required'
                    c.execute('INSERT INTO visit(bdm,outlet,start,distance,evidence,accuracy) VALUES(?,?,?,?,?,?)',(b,o,now(),dist,evidence,accuracy))
                elif action=='finish':
                    answers=x['answers']; collection=float(x['collection']); units=int(x['units']); followup=x['followup'].strip()
                    if len(answers)!=5 or not all(isinstance(a,str) and a.strip() for a in answers) or not math.isfinite(collection) or collection<0 or units<0 or not followup:raise ValueError('Complete all five answers and valid outcomes')
                    cur=c.execute('UPDATE visit SET end=?,answers=?,collection=?,units=?,followup=? WHERE id=? AND bdm=? AND outlet=? AND end IS NULL',(now(),json.dumps(answers),collection,units,followup,x['id'],b,o))
                    if not cur.rowcount:raise ValueError('No matching open visit')
                else:raise ValueError('Unknown action')
            self.reply({'ok':True})
        except (ValueError,KeyError,TypeError,sqlite3.Error) as e:self.reply({'error':str(e)},400)
if __name__=='__main__':
    print('FieldSync: http://localhost:8000',flush=True); ThreadingHTTPServer(('0.0.0.0',8000),Handler).serve_forever()
