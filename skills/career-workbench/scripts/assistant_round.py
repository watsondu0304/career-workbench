"""A visible, on-demand session. Only a reviewed, expiring plan can start deliveries."""
import base64
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import secrets
import sqlite3
import threading
import time

import board_store as db
from platform_pages import Browser, Stop, canonical, origin


def picture(payload):
    try:
        from PIL import Image, ImageOps
        source = base64.b64decode(db.string(payload, "data", True, 28000000), validate=True)
        if not 0 < len(source) <= 20 * 1024 * 1024:
            raise ValueError
        if source.startswith(b"%PDF-"):
            import pypdfium2 as pdf
            with pdf.PdfDocument(source) as doc:
                if len(doc) != 1:
                    raise ValueError
                page = doc[0]
                w, h = page.get_size()
                if min(w, h) < 1 or max(w, h) > 20000:
                    raise ValueError
                bitmap = page.render(scale=min(3, 2200 / max(w, h)))
                im = bitmap.to_pil().copy()
                bitmap.close()
        else:
            im = Image.open(BytesIO(source), formats=["JPEG", "PNG", "WEBP"])
            if im.width * im.height > 24000000 or getattr(im, "n_frames", 1) != 1:
                raise ValueError
            im = ImageOps.exif_transpose(im)
        im.thumbnail((2200, 2200))
        flat = Image.new("RGB", im.size, "white")
        rgba = im.convert("RGBA")
        flat.paste(rgba, mask=rgba.getchannel("A"))
        out = BytesIO()
        flat.save(out, "PNG")
        if out.tell() > 8 * 1024 * 1024:
            raise ValueError
        return out.getvalue()
    except ImportError:
        raise Stop("图片需要 Pillow，单页 PDF 还需要 pypdfium2。") from None
    except Exception:
        raise Stop("请选择 20 MiB 内的 PNG、JPEG、WebP 或单页 PDF。转换后 PNG 需在 8 MiB 内。") from None


def reserve(path, r, revision):
    link = r["posting_url"]
    if not canonical(link) or canonical(link) != link:
        raise Stop("请使用已核实的单岗直链。")
    with db.write_transaction(path) as con:
        check_revision(con, revision)
        for row in con.execute("""SELECT r.*, a.record_id AS submitted,d.record_id AS attempted FROM records r
                LEFT JOIN applications a ON a.record_id=r.id LEFT JOIN deliveries d ON d.record_id=r.id
                WHERE r.kind='job'"""):
            if (canonical(row["posting_url"]) == link or (row["employer_key"] == db.key(r["employer"])
                    and row["role_key"] == db.key(r["role"]) and db.compatible(row, {"city": r["city"]}))):
                if row["submitted"] or row["attempted"] or row["decision"] == "hide":
                    raise Stop("同岗已有记录，暂停并核实。")
        try:
            con.execute("INSERT INTO deliveries VALUES(?,?,?,?,?,?)",
                        (link, r["id"], db.stamp(), "待核", "未执行", "未执行"))
        except sqlite3.IntegrityError:
            raise Stop("本岗已经保留联系保护锁。") from None
        db.log(con, r["id"], "联系", "沟通入口 · 待核")


def check_revision(con, revision):
    if con.execute("SELECT revision FROM board_version").fetchone()[0] != revision:
        raise Stop("台账发生变化，停止并重新预览。")


def mark(path, r, kind, result, version=""):
    labels = {"message": "文字", "picture": "图片", "formal": "正式投递"}
    with db.write_transaction(path) as con:
        if kind not in labels:
            raise ValueError("未知回执。")
        con.execute("UPDATE deliveries SET " + kind + "=? WHERE record_id=?", (result, r["id"]))
        db.log(con, r["id"], labels[kind], result)
        if kind == "formal" and result == "已回执":
            today = dt.date.today().isoformat()
            con.execute("INSERT OR IGNORE INTO applications VALUES (?,?,?,?)", (r["id"], today, today, version))
            if not db.extras(con, r["id"]).get("receipt"):
                db.set_extra(con, r["id"], {"receipt": "平台同岗成功标记 · " + db.stamp()})


class Session:
    def __init__(self, path):
        self.path = path
        self.stop = threading.Event()
        self.browser = Browser(self.stop)
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.lock = threading.Lock()
        self.plan = self.png = self.preview_id = None
        self.busy = False
        self.status = "只筛选 · 未授权联系"

    def clear(self):
        self.png = self.plan = self.preview_id = None

    def close(self):
        self.stop.set()
        self.clear()
        self.worker.submit(self.browser.close)
        self.worker.shutdown(wait=True)

    def receive(self, command, payload):
        db.fields(payload)
        with self.lock:
            if command == "stop":
                self.stop.set()
                self.clear()
                self.status = "已请求停止，已发出的操作请到原平台核对。"
            elif command == "progress":
                if self.plan and self.plan["expiry"] < time.monotonic():
                    self.clear()
            elif self.busy:
                raise Stop("当前有任务正在进行。")
            elif command == "preview":
                self.clear()
                self.png = picture(payload)
                self.preview_id = secrets.token_urlsafe(20)
                return {"preview": base64.b64encode(self.png).decode("ascii"), "preview_id": self.preview_id}
            elif command == "plan":
                self.plan = None
                return self.review(payload)
            elif command == "clear":
                self.clear()
                self.status = "只筛选 · 本轮材料已清空"
            elif command in ("open", "capture", "run", "close"):
                plan = None
                if command == "run":
                    plan = self.plan
                    if (not plan or payload.get("token") != plan["token"] or payload.get("authorize") is not True
                            or time.monotonic() > plan["expiry"]):
                        raise Stop("请先预览并明确授权本轮名单和内容。")
                self.clear()
                self.stop.clear()
                self.busy = True
                self.status = "正在执行本轮操作…"
                self.worker.submit(self.execute, command, payload, plan)
            else:
                raise Stop("未知助手操作。")
            return {"busy": self.busy, "status": self.status}

    def review(self, payload):
        data = db.snapshot(self.path)
        ids = payload.get("ids")
        if (not isinstance(ids, list) or not 1 <= len(ids) <= 8 or any(type(i) is not int for i in ids)
                or len(set(ids)) != len(ids) or data["revision"] != payload.get("revision")):
            raise Stop("请刷新后明确选择 1 至 8 个不同岗位。")
        formal = payload.get("formal") is True
        version = db.resume_label(payload) if formal else ""
        if formal and not version:
            raise Stop("请先确认平台当前简历版本。")
        png = self.png if payload.get("picture") is True else None
        if payload.get("picture") is True and (not png or payload.get("preview_id") != self.preview_id):
            raise Stop("请先选择并预览本轮图片。")
        lookup = {r["id"]: r for r in data["records"]}
        items = []
        for ident in ids:
            r = lookup.get(ident)
            if (not r or r["kind"] != "job" or r["application"] or r["delivery"] or r["decision"] == "hide"
                    or r["fit"]["state"] != "可复核" or not r["detail"].get("recruiter")
                    or not canonical(r["posting_url"]) or canonical(r["posting_url"]) != r["posting_url"]):
                raise Stop("请核对来源、硬条件、招聘人和历史记录，仅选择可复核的平台岗位。")
            if items and origin(r["posting_url"]) != origin(items[0]["posting_url"]):
                raise Stop("每轮选择同一个平台。")
            items.append(r)
        token = secrets.token_urlsafe(20)
        self.plan = dict(token=token, expiry=time.monotonic()+300, revision=data["revision"],
                         items=items, png=png, formal=formal, version=version)
        return {"token": token, "picture": bool(png), "formal": formal, "version": version,
                "items": [dict(employer=r["employer"], role=r["role"], url=r["posting_url"],
                               recruiter=r["detail"]["recruiter"], message=r["fit"]["greeting"]) for r in items]}

    def execute(self, command, payload, plan):
        try:
            if command == "close":
                self.browser.close()
                self.status = "已关闭独立窗口。"
            elif command == "open":
                self.browser.start(payload.get("site"), db.string(payload, "query", True, 140), payload.get("channel"))
                self.status = "请在独立窗口登录、选择地区并打开岗位或结果页，随后点击读取。"
            elif command == "capture":
                limit = payload.get("limit")
                if type(limit) is not int or not 0 <= limit <= 20:
                    raise Stop("请选择连续筛选或读取 1 至 20 岗。")
                now = dt.datetime.now()
                batch = now.strftime("平台筛选 %H-%M-%S")
                count = 0
                for row in self.browser.capture(limit):
                    day = now.date().isoformat()
                    row["sources"] = [{"label": origin(row["posting_url"]) + " · 原岗观察",
                                       "url": row["posting_url"], "subject": row["employer"],
                                       "as_of": day, "evidence": row["jd"][:500]}]
                    db.import_batches(self.path, {"batches": [{"day": day, "batch": batch, "items": [row]}]})
                    count += 1
                    self.status = f"已保存 {count} 岗 · {batch}"
                self.status = f"筛选结束 · 保存 {count} 岗 · {batch}，可从筛选历史回看。"
            elif command == "run":
                revision = plan["revision"]
                for i, r in enumerate(plan["items"]):
                    if (i and self.stop.wait(7)) or self.stop.is_set() or time.monotonic() > plan["expiry"]:
                        raise Stop("授权到期或已停止。")
                    self.status = f"正在核对第 {i+1} 岗 · " + r["role"]
                    def lock():
                        nonlocal revision
                        if self.stop.is_set() or time.monotonic() > plan["expiry"]:
                            raise Stop("本轮已停止或授权已到期。")
                        reserve(self.path, r, revision)
                        revision += 1
                    def record(kind, result):
                        nonlocal revision
                        mark(self.path, r, kind, result, plan["version"])
                        revision += 1
                    self.browser.deliver(r, r["fit"]["greeting"], plan["png"], plan["formal"], lock, record)
                self.status = "本轮结束，请核对各岗回执。"
        except Stop as e:
            self.status = str(e)
        except Exception:
            self.status = "已停止。请核实本机依赖、页面结构、登录与平台回执。已尝试的岗位不会自动重发。"
        finally:
            self.busy = False
