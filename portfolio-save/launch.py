"""Run from the project root with .venv/bin/python portfolio-save/launch.py"""
import errno
from http.client import HTTPConnection, HTTPException
import sys, subprocess, webbrowser, time, json
from pathlib import Path
from urllib.request import urlopen
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
here=Path(__file__).resolve().parent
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

# A read-only, local snapshot. One refresh per process, shared across tabs.
import threading, math
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
UNIVERSE = ['NVDA', 'AMD', 'AVGO', 'MU', 'INTC', 'QCOM', 'MSFT', 'SHOP.TO', 'ADBE', 'CRM', 'AAPL', 'DELL', 'RY.TO', 'TD.TO', 'BMO.TO', 'BNS.TO', 'CM.TO', 'NA.TO', 'JPM', 'GS', 'MS', 'BLK', 'V', 'MA', 'AMZN', 'HD', 'MCD', 'SBUX', 'TSLA', 'F', 'WMT', 'COST', 'KO', 'PEP', 'GOOGL', 'META', 'NFLX', 'DIS', 'BCE.TO', 'T.TO', 'ENB.TO', 'TRP.TO', 'CNQ.TO', 'SU.TO', 'XOM', 'CVX', 'JNJ', 'PFE', 'LLY', 'UNH', 'CAT', 'DE', 'UPS', 'FDX', 'CNR.TO', 'CP.TO', 'NEE', 'DUK', 'FTS.TO', 'PLD', 'O', 'SPG', 'AEM.TO', 'NEM', 'LIN', 'APD']
_lock = threading.Lock()
_snapshot = dict(rows={}, busy=False, fetched=None, next_time=0)
def positive(v):
    try:
        v = float(v)
        if math.isfinite(v) and v > 0:
            return v
    except (ValueError, TypeError):
        pass

def stock_row(symbol, fx):
    import yfinance as yf
    import pandas as pd
    stock = yf.Ticker(symbol)
    bars = stock.history(period='2y', interval='1d', auto_adjust=False, timeout=10)
    bars = bars.sort_index().dropna(subset=['Close'])
    if bars.empty:
        return
    close = bars['Close']
    last = close.index[-1]
    cad = symbol.endswith('.TO')
    row = dict(date=last.date().isoformat(), price=positive(close.iloc[-1]),
               currency='CAD' if cad else 'USD', cap=None, size=None, changes={})
    if not row['price']:
        return
    for label, offset in [('1D',None),('1W',pd.DateOffset(weeks=1)),
                          ('1M',pd.DateOffset(months=1)),('1Y',pd.DateOffset(years=1))]:
        base = close.iloc[:-1] if offset is None else close.loc[:last-offset]
        if not base.empty and positive(base.iloc[-1]):
            row['changes'][label] = round(100*(row['price']/float(base.iloc[-1])-1), 2)
    try:
        meta = stock.get_info()
        if meta.get('currency') == row['currency']:
            row['cap'] = positive(meta.get('marketCap'))
            if row['cap'] and (cad or fx):
                row['size'] = row['cap'] if cad else row['cap'] * fx
    except Exception:
        pass
    return row

def refresh_map():
    try:
        import yfinance as yf
        try:
            fx = positive(yf.Ticker('CAD=X').history(period='5d', timeout=8)['Close'].dropna().iloc[-1])
        except Exception:
            fx = None
        def load(symbol):
            try:
                row = stock_row(symbol, fx)
                if row:
                    with _lock:
                        _snapshot['rows'][symbol] = row
            except Exception:
                pass
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(load, UNIVERSE))
    finally:
        with _lock:
            _snapshot.update(busy=False, fetched=datetime.now(timezone.utc).isoformat(),
                             next_time=time.monotonic()+(900 if _snapshot['rows'] else 60))

def map_data():
    with _lock:
        if not _snapshot['busy'] and time.monotonic() >= _snapshot['next_time']:
            _snapshot.update(busy=True, rows={}, fetched=None)
            threading.Thread(target=refresh_map, daemon=True).start()
        return json.dumps({k:_snapshot[k] for k in ('rows','busy','fetched')},allow_nan=False).encode()

class UI(BaseHTTPRequestHandler):
    def forward(self, path, body=None):
        connection = HTTPConnection("127.0.0.1", api_port, timeout=300)
        try:
            connection.request(self.command, path, body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            data = response.read()
        except (OSError, HTTPException):
            return self.send_error(502, "Simulator unavailable")
        finally:
            connection.close()
        self.send_response(response.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path == "/api/saved":
            from saved import handle
            return handle(self)
        if self.path not in ("/api/analyze", "/api/screen", "/api/stress"):
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            return self.send_error(400)
        if not 0 <= size <= 1048576:
            return self.send_error(413)
        if self.path == "/api/stress":
            from stress import replay
            try:
                data = json.dumps(replay(json.loads(self.rfile.read(size))),allow_nan=False).encode()
            except (ValueError,TypeError):
                return self.send_error(400)
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.forward(self.path[4:], self.rfile.read(size))

    def do_GET(self):
        if self.path == "/market-map":
            data = map_data()
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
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
                .replace("industry-ui/start.py", "portfolio-save/launch.py")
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

import socket, threading, uvicorn
from main import app
import backtesting
if Path(backtesting.__file__).resolve() != here / "backtesting.py":
    sys.exit("Wrong backtesting module loaded.")
with socket.socket() as listener, bind_ui() as server:
    listener.bind(("127.0.0.1",0))
    api_port=listener.getsockname()[1]
    worker=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=api_port))
    thread=threading.Thread(target=worker.run,kwargs={"sockets":[listener]},daemon=True)
    thread.start()
    try:
        for _ in range(150):
            if worker.started: break
            if not thread.is_alive(): sys.exit("API startup failed.")
            time.sleep(.1)
        else: sys.exit("API startup timed out.")
        url=f"http://127.0.0.1:{server.server_port}/"
        print(f"Attribution API {api_port} | Open {url}",flush=True)
        webbrowser.open(url)
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        worker.should_exit=True
        thread.join(5)
