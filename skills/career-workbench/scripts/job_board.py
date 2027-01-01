"""Run the Career Workbench board on loopback or import a batch into its private ledger."""

import argparse
import json
import sqlite3
import threading
import tempfile
import webbrowser
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_store as store
import public_search
import assistant_round


SKILL = Path(__file__).resolve().parents[1]
ASSETS = SKILL / "assets" / "job-board"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/board.css": ("board.css", "text/css; charset=utf-8"),
    "/board.js": ("board.js", "application/javascript; charset=utf-8"),
    "/workbench.js": ("workbench.js", "application/javascript; charset=utf-8"),
    "/industries.json": ("industries.json", "application/json; charset=utf-8"),
    "/example.json": ("example.json", "application/json; charset=utf-8"),
}
IMPORT_LIMIT = 8 * 1024 * 1024


class BoardHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def respond(self, status, body, mime="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    @property
    def address(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get("Host") != self.address:
            return self.respond(403, {"error": "请打开启动时显示的本机地址。"})
        if self.path in FILES:
            filename, mime = FILES[self.path]
            return self.respond(200, (ASSETS / filename).read_bytes(), mime)
        if self.path in ("/api/state", "/api/demo/state"):
            return self.respond(200, store.snapshot(self.server.demo if "/demo/" in self.path else self.server.database))
        self.respond(404, {"error": "页面不存在。"})

    def do_POST(self):
        if (self.headers.get("Host") != self.address
                or self.headers.get("Origin") not in (None, "http://" + self.address)
                or self.headers.get("X-Career-Board") != "1"):
            return self.respond(403, {"error": "请在本机看板操作。"})
        demo = self.path.startswith("/api/demo/")
        db = self.server.demo if demo else self.server.database
        route = self.path.replace("/api/demo/", "/api/", 1) if demo else self.path
        if not route.startswith("/api/"):
            return self.respond(404, {"error": "操作不存在。"})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "需要 JSON 格式。"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= (28000060 if route == "/api/assistant/preview" else IMPORT_LIMIT):
                return self.respond(413, {"error": "每次导入的文件应在 8 MiB 以内。"})
            payload = json.loads(self.rfile.read(length).decode("utf-8-sig"))
            store.fields(payload)
            if route == "/api/import":
                store.import_batches(db, payload)
            elif route == "/api/edit":
                store.edit(db, payload)
            elif route == "/api/view":
                store.save_view(db, payload)
                return self.respond(200, {})
            elif route == "/api/demo-load" and demo:
                store.import_batches(db, json.loads((ASSETS / "industries.json").read_bytes()))
            elif route == "/api/restore" and not demo and payload.get("trusted") is True:
                store.restore(db, payload.get("backup"))
            elif route == "/api/export":
                return self.respond(200, store.export_changes(db, payload.get("since")))
            elif route == "/api/suggest":
                p = store.career_fit.profile(payload)
                return self.respond(200, {"terms": store.career_fit.suggestions(p["industry"], p["experience"], p["keywords"])})
            elif route == "/api/search" and not demo:
                try:
                    results = public_search.search(payload)
                except Exception:
                    raise ValueError("未能核实公共来源，请检查连接、查询或雇主标识，稍后重试。") from None
                return self.respond(200, results)
            elif route.startswith("/api/assistant/") and not demo:
                return self.respond(200, self.server.session.receive(route.split("/")[-1], payload))
            elif route == "/api/exit":
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return self.respond(200, {})
            else:
                return self.respond(404, {"error": "操作不存在或当前为演示。"})
            self.respond(200, store.snapshot(db))
        except store.Conflict as error:
            self.respond(409, {"error": str(error)})
        except (TypeError, KeyError, AttributeError):
            self.respond(400, {"error": "文件或字段格式无效。"})
        except (ValueError, RecursionError) as error:
            self.respond(400, {"error": str(error)})
        except sqlite3.Error:
            self.respond(503, {"error": "写入未能完成，请刷新并核对台账。"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, help="private directory for this candidate's SQLite ledger")
    parser.add_argument("--desktop", action="store_true", help="open this computer's browser")
    parser.add_argument("--self-test", action="store_true", help="offline checks in an isolated temporary directory")
    parser.add_argument("--port", default=0, type=int, help="local port (default: select an available port)")
    parser.add_argument("--import-file", type=Path, help="import a JSON batch and exit")
    args = parser.parse_args()
    if args.self_test:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "offline.sqlite3"
            store.initialize(db)
            for name, _ in FILES.values():
                if not (ASSETS / name).stat().st_size:
                    raise ValueError("Missing asset")
            store.import_batches(db, json.loads((ASSETS / "industries.json").read_bytes()))
            if len(store.snapshot(db)["records"]) < 4:
                raise ValueError("Sample import failed")
            with ThreadingHTTPServer(("127.0.0.1", 0), BoardHandler):
                print("Career Workbench 1.2.0 OK")
        return
    if not args.data_dir and not args.desktop:
        parser.error("specify --data-dir")
    folder = (args.data_dir or Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CareerWorkbench" / "Board").resolve()
    if folder == SKILL or SKILL in folder.parents:
        parser.error("请在技能安装目录以外选择本人的台账目录。")
    if not 0 <= args.port <= 65535:
        parser.error("port must be in 0..65535")
    folder.mkdir(parents=True, exist_ok=True)
    database = folder / "career-board.sqlite3"
    store.initialize(database)
    if args.import_file:
        if args.import_file.stat().st_size > IMPORT_LIMIT:
            parser.error("每次导入的文件应在 8 MiB 以内。")
        store.import_batches(database, json.loads(args.import_file.read_text(encoding="utf-8-sig")))
        records = store.snapshot(database)["records"]
        print(f"Imported. {len(records)} distinct records in this workspace.")
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), BoardHandler) as server:
        server.database = database
        server.demo = folder / "career-demo.sqlite3"
        store.initialize(server.demo)
        server.session = assistant_round.Session(database)
        address = f"http://127.0.0.1:{server.server_port}"
        print(address, flush=True)
        if args.desktop:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.session.close()


if __name__ == "__main__":
    try:
        main()
    except (OSError, sqlite3.Error, ValueError) as error:
        sys.exit(str(error))
