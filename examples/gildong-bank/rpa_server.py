from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from time import monotonic, time
from urllib.parse import urlsplit
import json
import socket
import sqlite3

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "rpa_bank.sqlite"


def korea_today():
    return datetime.now(timezone(timedelta(hours=9))).date().isoformat()


def next_date(value, anchor):
    current = date.fromisoformat(value)
    month = current.month % 12 + 1
    year = current.year + (current.month == 12)
    return date(year, month, min(anchor, monthrange(year, month)[1])).isoformat()


def run_due(data, today):
    if not data or not data.get("orders"):
        return False
    accounts = {a["no"]: (i, a) for i, group in enumerate(data["accounts"]) for a in group}
    changed = False
    for order in data["orders"]:
        while order["status"] == "진행 중" and order["next"] <= today and order["left"] > 0:
            due = order["next"]
            sender = accounts.get(order["from"])
            receiver = accounts.get(order["to"])
            amount = order["amount"]
            result = "계좌 없음"
            if sender and receiver:
                result = "잔액 부족"
                if sender[1]["balance"] >= amount:
                    for (owner, account), other, change in ((sender, receiver[0], -amount), (receiver, sender[0], amount)):
                        account["balance"] += change
                        data["logs"][owner].insert(0, {
                            "date": today, "account": account["no"], "amount": change,
                            "name": "자동이체 · " + data["people"][other],
                            "after": account["balance"], "id": order["id"] + "_" + due
                        })
                    result = "완료"
            order["runs"].append({"due": due, "date": today, "result": result})
            order["left"] -= 1
            if order["left"] == 0:
                order["status"] = "만료"
            else:
                order["next"] = next_date(due, order["anchor"])
            changed = True
    return changed


class SharedBankServer(ThreadingHTTPServer):
    last_check = 0

    def service_actions(self):
        super().service_actions()
        if monotonic() - self.last_check < 10:
            return
        self.last_check = monotonic()
        try:
            with sqlite3.connect(DATABASE) as conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT data FROM bank WHERE id=1").fetchone()
                data = json.loads(row[0])
                if run_due(data, korea_today()):
                    conn.execute("UPDATE bank SET data=?, rev=rev+1 WHERE id=1", (json.dumps(data),))
        except (sqlite3.Error, KeyError, ValueError, TypeError) as exc:
            print("Schedule check:", exc, flush=True)


class Bank(BaseHTTPRequestHandler):
    def reply(self, status, content, media="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/", "/" + self.server.html.name):
            page = self.server.html.read_text(encoding="utf-8").replace('<html lang="ko">', '<html lang="ko" data-shared="yes">', 1)
            self.reply(200, page.encode(), "text/html")
        elif path in ("/financial_rates.html", "/deposit_strategy.html"):
            page = ROOT / path.lstrip("/")
            if not page.is_file():
                return self.reply(404, b"{}")
            self.reply(200, page.read_bytes(), "text/html")
        elif path == "/state":
            with sqlite3.connect(DATABASE) as conn:
                rev, data = conn.execute("SELECT rev, data FROM bank WHERE id=1").fetchone()
            self.reply(200, json.dumps({"rev": rev, "data": json.loads(data), "clock": round(time()*1000)}).encode())
        else:
            self.reply(404, b"{}")

    def do_POST(self):
        if self.path != "/state" or self.headers.get("Content-Type") != "application/json":
            return self.reply(400, b"{}")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 8000000:
                return self.reply(413, b"{}")
            msg = json.loads(self.rfile.read(size))
            rev, data = msg["rev"], msg["data"]
            if type(rev) != int or not isinstance(data, dict):
                return self.reply(400, b"{}")
            with sqlite3.connect(DATABASE) as conn:
                processed = run_due(data, korea_today())
                changed = conn.execute("UPDATE bank SET rev=rev+1, data=? WHERE id=1 AND rev=?", (json.dumps(data), rev)).rowcount
            self.reply(200 if changed else 409, json.dumps(({"rev": rev + 1, "data": data} if processed else {"rev": rev + 1}) if changed else {}).encode())
        except (KeyError, TypeError, ValueError):
            self.reply(400, b"{}")

def open_bank(filename, port):
    html = ROOT / filename
    if not html.is_file():
        raise SystemExit(f"Missing {filename}. Keep all example files in the same directory.")
    with sqlite3.connect(DATABASE) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS bank (id INTEGER PRIMARY KEY, rev INTEGER, data TEXT)")
        conn.execute("INSERT OR IGNORE INTO bank VALUES (1, 0, 'null')")
    service = SharedBankServer(("0.0.0.0", port), Bank)
    service.html = html
    print(f"Listening on 0.0.0.0:{port}", flush=True)
    print(f"{filename}   http://127.0.0.1:{port}", flush=True)
    print(f"Financial rates: http://127.0.0.1:{port}/financial_rates.html", flush=True)
    try:
        for ip in sorted(set(socket.gethostbyname_ex(socket.gethostname())[2])):
            print(f"LAN: http://{ip}:{port}", flush=True)
    except OSError:
        pass
    return service

if __name__ == "__main__":
    with open_bank("mock_bank.html", 8765) as service:
        service.serve_forever()
