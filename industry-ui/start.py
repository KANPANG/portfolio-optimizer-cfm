"""Run from the project root with .venv/bin/python industry-ui/start.py"""
import sys, subprocess, webbrowser, time, json
from pathlib import Path
from urllib.request import urlopen
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
here=Path(__file__).resolve().parent
def ready():
    try:
        with urlopen("http://127.0.0.1:8001/openapi.json",timeout=1) as f:
            return "/analyze" in json.load(f)["paths"]
    except Exception:
        return False
from urllib.parse import urlsplit,parse_qs
import re
def company_search(q):
    import yfinance as yf
    rows=yf.Search(q,max_results=30,news_count=0,lists_count=0,timeout=10).quotes
    out={}
    for item in rows:
        symbol=str(item.get('symbol','')).upper()
        if item.get('quoteType')!='EQUITY' or not re.fullmatch(r'[A-Z0-9][A-Z0-9.-]{0,19}',symbol):
            continue
        ex=item.get('exchange')
        if ex in ('TOR','VAN','CNQ','NEO') or symbol.endswith(('.TO','.V','.CN','.NE')):
            market='Canada'
        elif ex in ('NYQ','NMS','NCM','NGM','ASE','PCX','BTS','NYE'):
            market='US'
        else:
            continue
        out[symbol]=dict(symbol=symbol,market=market,name=item.get('longname') or item.get('shortname') or symbol,
            industry=item.get('industry'),sector=item.get('sector'))
    return list(out.values())

class UI(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path=="/companies":
            q=parse_qs(urlsplit(self.path).query).get("q",[""])[0].strip()
            if not 1<=len(q)<=80:
                return self.send_error(400)
            try:
                data=json.dumps(company_search(q)).encode()
            except Exception:
                return self.send_error(502,"Company search unavailable")
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path not in ("/","/index.html"):
            return self.send_error(404)
        data=(here/"index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
api=None
with ThreadingHTTPServer(("127.0.0.1",5173),UI) as server:
    try:
        if not ready():
            path=here.parent/"backend-v2"
            if not (path/"main.py").exists():
                sys.exit("Place industry-ui next to backend-v2 or start API v2 on port 8001.")
            api=subprocess.Popen([sys.executable,"-m","uvicorn","main:app","--app-dir",str(path),"--port","8001"])
            for _ in range(90):
                if api.poll() is not None: sys.exit("API failed. Check Terminal above.")
                if ready(): break
                time.sleep(.5)
            else: sys.exit("API not ready on port 8001.")
        print("Open http://127.0.0.1:5173/  •  Ctrl+C to stop",flush=True)
        webbrowser.open("http://127.0.0.1:5173/")
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        if api and api.poll() is None:
            api.terminate()
            api.wait()
