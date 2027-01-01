"""A private SQLite ledger for the local job board. Uses the Python standard library."""

import datetime as dt
import json
import sqlite3
import unicodedata
from pathlib import Path
import uuid
import career_fit
from contextlib import closing, contextmanager
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY, scope TEXT NOT NULL, kind TEXT NOT NULL,
    employer TEXT NOT NULL, employer_key TEXT NOT NULL, role TEXT NOT NULL, role_key TEXT NOT NULL,
    city TEXT NOT NULL, campaign TEXT NOT NULL, team TEXT NOT NULL,
    posting_id TEXT NOT NULL, code_key TEXT NOT NULL, posting_url TEXT NOT NULL, url_key TEXT NOT NULL,
    summary TEXT NOT NULL,
    decision TEXT NOT NULL DEFAULT 'open', resume_version TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS job_code ON records(scope, code_key) WHERE code_key <> '';
CREATE INDEX IF NOT EXISTS job_title ON records(scope, role_key);
CREATE INDEX IF NOT EXISTS employer_records ON records(kind, employer_key);
CREATE TABLE IF NOT EXISTS appearances (
    day TEXT NOT NULL, batch TEXT NOT NULL, record_id INTEGER NOT NULL REFERENCES records(id),
    PRIMARY KEY(day, batch, record_id)
);
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY, record_id INTEGER NOT NULL REFERENCES records(id),
    label TEXT NOT NULL, url TEXT NOT NULL, evidence TEXT NOT NULL, as_of TEXT NOT NULL,
    checked_on TEXT NOT NULL DEFAULT '', finding TEXT NOT NULL DEFAULT '',
    UNIQUE(record_id, label, url, evidence, as_of)
);
CREATE TABLE IF NOT EXISTS applications (
    record_id INTEGER PRIMARY KEY REFERENCES records(id), applied_on TEXT NOT NULL,
    confirmed_on TEXT NOT NULL, resume_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS board_version (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL);
INSERT OR IGNORE INTO board_version VALUES (1, 0);
CREATE TABLE IF NOT EXISTS extras (record_id INTEGER PRIMARY KEY REFERENCES records(id), data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evidence_info (source_id INTEGER PRIMARY KEY REFERENCES sources(id), subject TEXT, scope TEXT);
CREATE TABLE IF NOT EXISTS events (
    uid TEXT PRIMARY KEY, record_id INTEGER REFERENCES records(id), rev INTEGER, at TEXT, action TEXT, note TEXT
);
CREATE INDEX IF NOT EXISTS changes ON events(rev,record_id);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS deliveries (
    link TEXT PRIMARY KEY, record_id INTEGER UNIQUE REFERENCES records(id), at TEXT,
    message TEXT, picture TEXT, formal TEXT
);
"""


class Conflict(ValueError):
    """An edit was based on an older view of the ledger."""


def connect(path):
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def initialize(path):
    with closing(connect(path)) as con:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "records" in tables and "events" not in tables:
            backup = Path(path).with_suffix(".v1.1.backup.sqlite3")
            if not backup.exists():
                with closing(sqlite3.connect(backup)) as old:
                    con.backup(old)
        con.executescript(SCHEMA)


@contextmanager
def write_transaction(path):
    with closing(connect(path)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        before = con.total_changes
        yield con
        if con.total_changes != before:
            con.execute("UPDATE board_version SET revision=revision+1 WHERE id=1")


def fields(value):
    if not isinstance(value, dict):
        raise ValueError("每个对象请使用 JSON 字段和值。")
    return value


def string(row, key, required=False, limit=4000):
    value = row.get(key, "")
    if not isinstance(value, str) or len(value) > limit or "\x00" in value:
        raise ValueError(f"{key} 需要长度不超过 {limit} 的文字。")
    value = value.strip()
    if required and not value:
        raise ValueError(f"请填写 {key}。")
    return value


def iso_date(value, required=False):
    if not value and not required:
        return ""
    try:
        return_date = dt.date.fromisoformat(value)
        if return_date.isoformat() != value:
            raise ValueError
    except ValueError:
        raise ValueError("日期格式应为 YYYY-MM-DD。") from None
    return value


def key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def sequence(value, name):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{name} 需要至少一条记录。")
    return value


def resume_label(row):
    value = string(row, "resume_version", limit=240)
    if "/" in value or "\\" in value:
        raise ValueError("简历版本请填文件名或版本标签。")
    return value


def web_url(row, name):
    value = string(row, name, limit=2500)
    if value:
        parts = urlsplit(value)
        if (parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None
                or any(c.isspace() or ord(c) < 32 for c in value) or "\\" in value):
            raise ValueError(f"{name} 需要完整的 HTTP 或 HTTPS 网址。")
    return value


def posting_link_key(url):
    if not url:
        return ""
    from platform_pages import canonical
    if canonical(url):
        return canonical(url)
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in {"gclid", "fbclid"}]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path, urlencode(query), parts.fragment))


def compatible(row, given):
    return all(not row[field] or not value or key(row[field]) == key(value) for field, value in given.items())


def record_id(con, row):
    kind = string(row, "kind", True)
    if kind not in {"job", "lead"}:
        raise ValueError("kind 应为 job（具体岗位）或 lead（待核线索）。")
    employer, role = (string(row, k, True, 240) for k in ("employer", "role"))
    city, campaign, team, code = (string(row, k, limit=240) for k in ("city", "campaign", "team", "posting_id"))
    posting_url = web_url(row, "posting_url")
    if kind == "lead" and posting_url:
        raise ValueError("单岗原文 posting_url 属于具体岗位；线索入口请放在 sources。")
    scope_fields = {"city": city, "campaign": campaign, "team": team}
    def scope_key(values):
        return json.dumps([kind, key(employer)] + [key(v) for v in values.values()], ensure_ascii=False)
    scope = scope_key(scope_fields)
    code_key, role_key, url_key = key(code), key(role), posting_link_key(posting_url)
    from platform_pages import canonical
    posting_url = canonical(posting_url) or posting_url
    summary = string(row, "summary")
    matches = []
    if code_key or url_key:
        candidates = con.execute("""
            SELECT * FROM records WHERE kind=? AND employer_key=? AND
            ((code_key<>'' AND code_key=?) OR (url_key<>'' AND url_key=?))
        """, (kind, key(employer), code_key, url_key))
        qualified = [r for r in candidates if compatible(r, {**scope_fields, "posting_id": code})]
        matches = [r for r in qualified if url_key and r["url_key"] == url_key]
        if not matches:
            matches = [r for r in qualified if not (
                url_key and r["url_key"] and url_key != r["url_key"] and role_key != r["role_key"]
            )]
            if len(matches) > 1:
                same_title = [r for r in matches if r["role_key"] == role_key]
                if len(same_title) == 1:
                    matches = same_title
    if not matches:
        names = con.execute("SELECT * FROM records WHERE scope=? AND role_key=?", (scope, role_key)).fetchall()
        matches = [r for r in names if compatible(r, {"posting_id": code})
                   and (not r["url_key"] or not url_key or r["url_key"] == url_key)]
    if len(matches) > 1:
        raise ValueError(f"「{role}」可能对应多个岗位，请核对并补充编号、单岗原文、城市或招聘批次。")
    if matches:
        found = matches[0]
        enriched = {k: found[k] or v for k, v in scope_fields.items()}
        updates = (scope_key(enriched), *enriched.values(), found["posting_id"] or code,
                   found["code_key"] or code_key, found["posting_url"] or posting_url,
                   found["url_key"] or url_key, found["summary"] or summary)
        columns = ("scope", "city", "campaign", "team", "posting_id", "code_key", "posting_url", "url_key", "summary")
        if tuple(found[k] for k in columns) != updates:
            con.execute("""UPDATE records SET scope=?,city=?,campaign=?,team=?,posting_id=?,code_key=?,
                           posting_url=?,url_key=?,summary=? WHERE id=?""", (*updates, found["id"]))
        return found["id"]
    return con.execute("""
        INSERT INTO records(scope,kind,employer,employer_key,role,role_key,city,campaign,team,
                            posting_id,code_key,posting_url,url_key,summary)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (scope, kind, employer, key(employer), role, role_key, city, campaign, team,
          code, code_key, posting_url, url_key, summary)).lastrowid


def add_source(con, ident, source):
    fields(source)
    label = string(source, "label", True, 240)
    evidence = string(source, "evidence", True, 32000)
    url = web_url(source, "url")
    as_of = iso_date(string(source, "as_of"))
    con.execute("INSERT OR IGNORE INTO sources(record_id,label,url,evidence,as_of) VALUES (?,?,?,?,?)",
                (ident, label, url, evidence, as_of))
    sid = con.execute("SELECT id FROM sources WHERE record_id=? AND label=? AND url=? AND evidence=? AND as_of=?",
                      (ident, label, url, evidence, as_of)).fetchone()[0]
    subject = string(source, "subject", limit=240)
    scope = string(source, "scope") or "job"
    if scope not in ("job", "company", "lead"):
        raise ValueError("来源适用范围须为 job、company 或 lead。")
    con.execute("INSERT OR IGNORE INTO evidence_info VALUES (?,?,?)", (sid, subject, scope))
    return sid


def import_batches(path, data):
    batches = sequence(fields(data).get("batches"), "batches")
    with write_transaction(path) as con:
        for part in batches:
            fields(part)
            day = iso_date(string(part, "day"), True)
            batch = string(part, "batch", True, 180)
            for row in sequence(part.get("items"), "items"):
                before = con.total_changes
                ident = record_id(con, fields(row))
                merge_detail(con, ident, row)
                con.execute("INSERT OR IGNORE INTO appearances VALUES (?,?,?)", (day, batch, ident))
                for source in sequence(row.get("sources"), "sources"):
                    add_source(con, ident, source)
                if con.total_changes > before:
                    log(con, ident, "检索", day + " · " + batch)


def snapshot(path):
    with closing(connect(path)) as con:
        con.execute("BEGIN")
        rows = {}
        for r in con.execute("""SELECT id,kind,employer,role,city,campaign,team,posting_id,posting_url,
                                       summary,decision,resume_version FROM records ORDER BY id"""):
            rows[r["id"]] = dict(r, appearances=[], sources=[], application=None, detail={}, history=[], delivery=None)
        for extra in con.execute("SELECT * FROM extras"):
            rows[extra["record_id"]]["detail"] = json.loads(extra["data"])
        for event in con.execute("SELECT * FROM events ORDER BY rowid"):
            rows[event["record_id"]]["history"].append(dict(event))
        for entry in con.execute("SELECT * FROM deliveries"):
            rows[entry["record_id"]]["delivery"] = dict(entry)
        for a in con.execute("SELECT * FROM appearances ORDER BY day DESC,batch"):
            rows[a["record_id"]]["appearances"].append({"day": a["day"], "batch": a["batch"]})
        for s in con.execute("""SELECT s.*, coalesce(e.subject,'') AS subject, coalesce(e.scope,'job') AS scope
                                FROM sources s LEFT JOIN evidence_info e ON s.id=e.source_id ORDER BY s.id"""):
            rows[s["record_id"]]["sources"].append(dict(s))
        for a in con.execute("SELECT * FROM applications"):
            rows[a["record_id"]]["application"] = dict(a)
        revision = con.execute("SELECT revision FROM board_version WHERE id=1").fetchone()[0]
        person = setting(con, "profile")
        for row in rows.values():
            row["fit"] = career_fit.evaluate(person, row)
        return {"revision": revision, "records": list(rows.values()), "profile": person,
                "view": setting(con, "view")}


def update_application(con, rec, data, action):
    if rec["kind"] != "job" or data.get("confirmed") is not True:
        raise ValueError("请针对一个具体岗位确认已实际投递。")
    ident = rec["id"]
    day = iso_date(string(data, "applied_on"))
    version = resume_label(data)
    saved = con.execute("SELECT * FROM applications WHERE record_id=?", (ident,)).fetchone()
    if action == "apply":
        if saved:
            if (day, version) != (saved["applied_on"], saved["resume_version"]):
                raise Conflict("此岗位已登记。请回读记录后使用「修改实投信息」。")
            return
        con.execute("INSERT INTO applications VALUES (?,?,?,?)",
                    (ident, day, dt.date.today().isoformat(), version))
    elif saved:
        con.execute("UPDATE applications SET applied_on=?, resume_version=? WHERE record_id=?", (day, version, ident))
    else:
        raise ValueError("请先逐岗确认投递。")


def edit(path, data):
    fields(data)
    action = string(data, "action", True)
    with write_transaction(path) as con:
        revision = con.execute("SELECT revision FROM board_version WHERE id=1").fetchone()[0]
        if type(data.get("revision")) is not int or data["revision"] != revision:
            raise Conflict("台账已更新。请核对最新记录后再保存。")
        if action == "profile":
            person = career_fit.profile(data.get("profile"))
            prior = setting(con, "profile")
            if any(person.get(k) != prior.get(k) for k in ("experience", "skills", "licenses", "shifts", "region", "target")):
                for info in con.execute("SELECT * FROM extras").fetchall():
                    if json.loads(info["data"]).get("eligibility") == "符合":
                        set_extra(con, info["record_id"], {"eligibility": "待核"})
                        log(con, info["record_id"], "资料更新", "请重新核实门槛")
            save_setting(con, "profile", person)
            return
        if type(data.get("id")) is not int:
            raise ValueError("请选择一条记录。")
        rec = con.execute("SELECT * FROM records WHERE id=?", (data["id"],)).fetchone()
        if rec is None:
            raise ValueError("找不到这条记录。")
        ident = rec["id"]
        before = con.total_changes
        note = ""
        if action == "decision":
            decision = string(data, "decision", True)
            if decision not in {"open", "keep", "hide"}:
                raise ValueError("筛选状态无效。")
            con.execute("UPDATE records SET decision=? WHERE id=? AND decision<>?", (decision, ident, decision))
            note = {"keep": "留意", "open": "恢复", "hide": "划掉"}[decision]
        elif action == "resume":
            if rec["kind"] != "job":
                raise ValueError("请先核实具体岗位，再关联简历。")
            version = resume_label(data)
            con.execute("UPDATE records SET resume_version=? WHERE id=? AND resume_version<>?", (version, ident, version))
            note = version
        elif action == "check":
            day = iso_date(string(data, "checked_on"), True)
            finding = string(data, "finding", True)
            if type(data.get("source_id")) is not int:
                raise ValueError("请指定本条记录的来源。")
            changed = con.execute("UPDATE sources SET checked_on=?, finding=? WHERE id=? AND record_id=?",
                                  (day, finding, data["source_id"], ident))
            if changed.rowcount != 1:
                raise ValueError("找不到该岗位的指定来源。")
            scope = string(data, "scope") or "job"
            if scope not in {"job", "company", "lead"}:
                raise ValueError("核对的资料类型无效。")
            con.execute("INSERT OR REPLACE INTO evidence_info VALUES (?,?,?)",
                        (data["source_id"], string(data, "subject", limit=240), scope))
            note = day + " · " + finding
        elif action == "source":
            add_source(con, ident, data)
            note = string(data, "label")
        elif action == "detail":
            merge_detail(con, ident, data, edit=True)
            note = string(data, "eligibility") or "更新职位资料"
        elif action == "stage":
            if not con.execute("SELECT 1 FROM applications WHERE record_id=?", (ident,)).fetchone():
                raise ValueError("请先核实实投。")
            note = string(data, "stage", True, 180)
            set_extra(con, ident, {"stage": note})
        elif action in {"apply", "amend"}:
            update_application(con, rec, data, action)
            if "receipt" in data:
                set_extra(con, ident, {"receipt": string(data, "receipt", limit=1000)})
            note = " · ".join(filter(None, (string(data, "applied_on"), resume_label(data), string(data, "receipt"))))
        else:
            raise ValueError("未知操作。")
        if con.total_changes > before:
            log(con, ident, {"decision": "筛选", "resume": "备稿", "check": "核对", "source": "来源",
                             "detail": "岗位", "apply": "已投", "amend": "更正", "stage": "进度"}[action], note)


def stamp():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def log(con, ident, action, note="", uid=None, at=None):
    rev = con.execute("SELECT revision+1 FROM board_version").fetchone()[0]
    con.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?)",
                (uid or uuid.uuid4().hex, ident, rev, at or stamp(), action, note))


def setting(con, name):
    row = con.execute("SELECT value FROM settings WHERE name=?", (name,)).fetchone()
    return json.loads(row[0]) if row else {}


def save_setting(con, name, value):
    con.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (name, json.dumps(value, ensure_ascii=False)))


def save_view(path, data):
    view = {k: string(fields(data), k, limit=180) for k in ("day", "batch", "category", "phase")}
    view["selected"] = data.get("selected") if type(data.get("selected")) is int else None
    with closing(connect(path)) as con, con:
        save_setting(con, "view", view)


def extras(con, ident):
    row = con.execute("SELECT data FROM extras WHERE record_id=?", (ident,)).fetchone()
    return json.loads(row[0]) if row else {}


def set_extra(con, ident, values):
    old = extras(con, ident)
    merged = {**old, **values}
    if old != merged:
        con.execute("INSERT OR REPLACE INTO extras VALUES (?,?)", (ident, json.dumps(merged, ensure_ascii=False)))


def merge_detail(con, ident, row, edit=False):
    old = extras(con, ident)
    update = {}
    for name in ("jd", "salary", "shift", "requirements", "recruiter", "eligibility"):
        if name not in row or (name == "eligibility" and not edit):
            continue
        value = string(row, name, limit=120000 if name == "jd" else 600)
        if edit or (value and not old.get(name)):
            update[name] = value
        elif value and old.get(name) != value:
            # A changed description requires review. Retain both observations.
            update["pending_" + name] = value
            update["eligibility"] = "待核"
        if edit and "pending_" + name in old:
            update["pending_" + name] = ""
    if not edit and old.get("eligibility") == "符合" and any(v and v != old.get(k) for k,v in update.items()):
        update["eligibility"] = "待核"
    if update.get("eligibility", "") not in ("", "待核", "符合", "不符合"):
        raise ValueError("门槛核对结果无效。")
    set_extra(con, ident, update)


def export_changes(path, since=0):
    data = snapshot(path)
    if type(since) is not int or not 0 <= since <= data["revision"]:
        raise ValueError("请填写本机上次导出的版本号。")
    rows = []
    for r in data["records"]:
        if since and not any(e["rev"] > since for e in r["history"]):
            continue
        rows.append({k: v for k, v in r.items() if k not in ("fit", "id")})
    return {"format": "career-ledger-2", "since": since, "revision": data["revision"], "records": rows}


def legacy_rows(data):
    for a in sequence(data.get("applications"), "applications"):
        fields(a)
        when = iso_date(string(a, "confirmed_on"), True)
        yield {**a, "kind": "job", "posting_url": a.get("posting_url") or "",
               "sources": [{"label": "本人旧台账", "evidence": "已确认投递", "as_of": when}],
               "appearances": [{"day": when, "batch": "旧台账"}],
               "application": {"confirmed_on": when, "applied_on": a.get("applied_on") or "",
                               "resume_version": a.get("resume_version") or ""}}


def restore(path, data):
    """Explicitly trusted private backups only. Add missing facts, preserve local choices."""
    if fields(data).get("format") == "career-ledger-2":
        rows = data.get("records")
        if not isinstance(rows, list):
            raise ValueError("无效的台账文件。")
    else:
        rows = legacy_rows(data)
    with write_transaction(path) as con:
        for row in rows:
            fields(row)
            before = con.total_changes
            ident = record_id(con, row)
            new = not con.execute("SELECT 1 FROM appearances WHERE record_id=?", (ident,)).fetchone()
            local = {x[0] for x in con.execute("SELECT uid FROM events WHERE record_id=?", (ident,))}
            incoming = {string(fields(e), "uid", True, 80) for e in row.get("history", [])}
            follow = bool(local) and local < incoming
            for a in sequence(row.get("appearances"), "appearances"):
                con.execute("INSERT OR IGNORE INTO appearances VALUES(?,?,?)",
                            (iso_date(string(fields(a), "day"), True), string(a, "batch", True, 180), ident))
            for s in sequence(row.get("sources"), "sources"):
                sid = add_source(con, ident, s)
                if s.get("finding"):
                    con.execute("UPDATE sources SET checked_on=?,finding=? WHERE id=? AND (finding='' OR ?)",
                                (iso_date(string(s, "checked_on"), True), string(s, "finding"), sid, follow))
                    if follow:
                        con.execute("UPDATE evidence_info SET subject=?,scope=? WHERE source_id=?",
                                    (string(s, "subject", limit=240), string(s, "scope") or "job", sid))
            detail = fields(row.get("detail", {}))
            merge_detail(con, ident, detail, edit=follow or new)
            old = extras(con, ident)
            for name in ("receipt", "stage"):
                if name in detail and (not old.get(name) or follow):
                    set_extra(con, ident, {name: string(detail, name, limit=1000)})
            if new or follow:
                decision = string(row, "decision") or "open"
                if decision not in {"open", "hide", "keep"}:
                    raise ValueError("未知筛选状态。")
                con.execute("UPDATE records SET decision=?,resume_version=? WHERE id=?",
                            (decision, resume_label(row), ident))
            app = row.get("application")
            if app is not None:
                if row["kind"] != "job":
                    raise ValueError("线索不能标记为已投。")
                con.execute("INSERT OR " + ("REPLACE" if follow else "IGNORE") + " INTO applications VALUES (?,?,?,?)",
                            (ident, iso_date(string(fields(app), "applied_on")),
                             iso_date(string(app, "confirmed_on"), True), resume_label(app)))
            if row.get("delivery"):
                d = fields(row["delivery"])
                link = web_url(d, "link")
                if not link or link != row.get("posting_url"):
                    raise ValueError("联系记录与岗位链接不符。")
                con.execute("INSERT OR IGNORE INTO deliveries VALUES(?,?,?,?,?,?)",
                            (link, ident, string(d, "at", True, 80),
                             *[string(d, k, limit=80) for k in ("message", "picture", "formal")]))
                if follow:
                    con.execute("UPDATE deliveries SET message=?,picture=?,formal=? WHERE record_id=? AND link=?",
                                (*[string(d, k, limit=80) for k in ("message", "picture", "formal")], ident, link))
            for ev in row.get("history", []):
                log(con, ident, string(fields(ev), "action", True, 60), string(ev, "note", limit=5000),
                    string(ev, "uid", True, 80), string(ev, "at", True, 80))
            if con.total_changes > before and not row.get("history"):
                log(con, ident, "合并台账")
