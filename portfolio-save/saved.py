"""Local, per-user storage shared by all Portfolio Lab launcher ports."""
from pathlib import Path
from contextlib import closing
import json, sqlite3, re, uuid
from main import Analysis
from pydantic import ValidationError

def change(req):
    if not isinstance(req,dict):
        raise ValueError('Invalid request.')
    action=req.get('action')
    folder=Path.home()/'.portfolio-lab'
    folder.mkdir(mode=0o700,exist_ok=True)
    with closing(sqlite3.connect(folder/'portfolios.sqlite3')) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS plans (id TEXT PRIMARY KEY, name TEXT UNIQUE, settings TEXT, updated TEXT)')
        if action=='save':
            name=req.get('name')
            if not isinstance(name,str) or not 1<=len(name.strip())<=60 or not name.isprintable():
                raise ValueError('Use a name with 1 to 60 printable characters.')
            data=req.get('parameters')
            if not isinstance(data,dict) or set(data)!=set(Analysis.model_fields):
                raise ValueError('Choose a complete Portfolio Lab settings file.')
            try:
                model=Analysis.model_validate(data)
            except ValidationError as err:
                e=err.errors()[0]
                raise ValueError('Check '+'.'.join(map(str,e['loc']))+' '+e['msg']) from err
            if any(not re.fullmatch(r'[A-Z0-9][A-Z0-9.-]{0,19}',s) for s in model.tickers):
                raise ValueError('Check stock symbols.')
            try:
                db.execute("INSERT INTO plans VALUES (?,?,?,datetime('now'))",(uuid.uuid4().hex,name.strip(),model.model_dump_json()))
            except sqlite3.IntegrityError:
                raise ValueError('That name is already in use. Choose another name.')
        elif action=='delete':
            if not isinstance(req.get('id'),str) or not db.execute('DELETE FROM plans WHERE id=?',(req['id'],)).rowcount:
                raise ValueError('Portfolio already removed. Reopen to refresh.')
        elif action!='list':
            raise ValueError('Unknown action.')
        return [dict(id=i,name=n,parameters=json.loads(s),updated=d.replace(' ','T')+'Z') for i,n,s,d in db.execute('SELECT * FROM plans ORDER BY rowid DESC')]

def handle(ui):
    port=ui.server.server_port
    host=ui.headers.get('Host')
    if host not in (f'localhost:{port}',f'127.0.0.1:{port}') or ui.headers.get('Origin')!='http://'+host:
        return ui.send_error(403)
    try:
        size=int(ui.headers.get('Content-Length',0))
        if not 0<size<=32768 or ui.headers.get_content_type()!='application/json':
            raise ValueError('Invalid request size or type.')
        data=change(json.loads(ui.rfile.read(size)))
        code=200
    except (ValueError,RecursionError) as e:
        code,data=400,dict(error=str(e)[:180])
    except (sqlite3.Error,OSError):
        code,data=500,dict(error='Cannot access local storage. Check folder permissions or free space.')
    raw=json.dumps(data).encode()
    ui.send_response(code)
    ui.send_header('Content-Type','application/json')
    ui.send_header('Cache-Control','no-store')
    ui.send_header('Content-Length',str(len(raw)))
    ui.end_headers()
    ui.wfile.write(raw)
