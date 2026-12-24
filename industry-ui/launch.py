"""Run from the project root with .venv/bin/python industry-ui/launch.py"""
import errno
from http.client import HTTPConnection, HTTPException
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
    def forward(self, path, body=None):
        connection = HTTPConnection("127.0.0.1", 8001, timeout=300)
        try:
            connection.request(self.command, path, body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            data = response.read()
        except (OSError, HTTPException):
            return self.send_error(502, "Simulator unavailable on port 8001")
        finally:
            connection.close()
        self.send_response(response.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path not in ("/api/analyze", "/api/screen"):
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            return self.send_error(400)
        if not 0 <= size <= 1048576:
            return self.send_error(413)
        self.forward(self.path[4:], self.rfile.read(size))

    def do_GET(self):
        if self.path == "/api/openapi.json":
            return self.forward("/openapi.json")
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
        data = ((here / "index.html").read_text(encoding="utf-8")
                .replace("http://127.0.0.1:8001", "/api")
                .replace(":5173", f":{self.server.server_port}")
                .replace("industry-ui/start.py", "industry-ui/launch.py")
                .encode("utf-8"))
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
api=None
def bind_ui():
    for port in (5173, 5174, 5175, 0):
        try:
            return ThreadingHTTPServer(("127.0.0.1", port), UI)
        except OSError as error:
            if error.errno != errno.EADDRINUSE or not port:
                raise

with bind_ui() as server:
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
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Open {url}  •  Ctrl+C to stop",flush=True)
        webbrowser.open(url)
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        if api and api.poll() is None:
            api.terminate()
            api.wait()
