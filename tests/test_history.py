from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
import datetime as dt
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/career-workbench/scripts"))
import board_store as store
import assistant_round as assistant
from platform_pages import canonical, Stop


class History(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.path = Path(self.home.name) / "ledger.sqlite3"
        self.copy = Path(self.home.name) / "copy.sqlite3"
        store.initialize(self.path)
        store.initialize(self.copy)
        self.link = "https://www.zhipin.com/job_detail/demo123.html"
        self.item = dict(employer="示例", role="茶饮师", kind="job", jd="制作奶茶", posting_url=self.link,
                         sources=[dict(label="原文", evidence="测试", subject="示例")])
        self.load()

    def load(self):
        store.import_batches(self.path, {"batches":[{"day":"2026-04-01","batch":"晨间","items":[self.item]}]})

    def edit(self, action, **kw):
        store.edit(self.path, dict(revision=store.snapshot(self.path)["revision"],action=action,id=1,**kw))

    def test_upgrade(self):
        # Simulate the public 1.1 schema without any real data.
        self.edit("apply", confirmed=True, applied_on="2026-05-01", resume_version="original")
        with closing(sqlite3.connect(self.path)) as db, db:
            for table in ["events","extras","evidence_info","settings","deliveries"]:
                db.execute("DROP TABLE "+table)
        store.initialize(self.path)
        old = self.path.with_suffix(".v1.1.backup.sqlite3")
        before = old.read_bytes()
        self.assertEqual(store.snapshot(self.path)["records"][0]["application"]["resume_version"],"original")
        self.edit("stage", stage="面试")
        store.initialize(self.path)
        self.assertEqual(old.read_bytes(), before)

    def test_export_increment_and_restore(self):
        self.edit("decision", decision="keep")
        data = store.export_changes(self.path)
        store.restore(self.copy,data)
        before = store.snapshot(self.copy)
        store.restore(self.copy,data)
        self.assertEqual(store.snapshot(self.copy), before)
        self.assertEqual(store.export_changes(self.path,data["revision"])["records"], [])
        self.edit("apply", confirmed=True, applied_on="2026-05-01", resume_version="V1", receipt="回执")
        self.edit("stage",stage="复试")
        inc = store.export_changes(self.path,data["revision"])
        store.restore(self.copy,inc)
        row = store.snapshot(self.copy)["records"][0]
        self.assertEqual(row["application"]["resume_version"], "V1")
        self.assertEqual(row["detail"]["receipt"],"回执")
        self.assertEqual(row["detail"]["stage"],"复试")
        self.assertEqual(len(row["history"]),4)

    def test_increment_uses_common_history_and_keeps_local_edits(self):
        first = store.export_changes(self.path)
        store.restore(self.copy,first)
        self.edit("decision",decision="keep")
        second = store.export_changes(self.path,first["revision"])
        store.restore(self.copy,second)
        self.assertEqual(store.snapshot(self.copy)["records"][0]["decision"],"keep")
        store.edit(self.copy,dict(revision=store.snapshot(self.copy)["revision"],id=1,action="decision",decision="hide"))
        self.edit("decision",decision="open")
        store.restore(self.copy,store.export_changes(self.path,second["revision"]))
        self.assertEqual(store.snapshot(self.copy)["records"][0]["decision"],"hide")

    def test_old_json_and_rollback(self):
        app = dict(employer="示例", role="茶饮师", posting_url=self.link, confirmed_on="2026-02-01",
                   applied_on=None,resume_version="old")
        store.restore(self.path, {"applications":[app]})
        store.restore(self.path, {"applications":[dict(app, resume_version="wrong")]})
        state = store.snapshot(self.path)
        self.assertEqual(state["records"][0]["application"]["resume_version"], "old")
        with self.assertRaises(ValueError):
            store.restore(self.path, {"applications":[dict(app,employer="其他"),{}]})
        self.assertEqual(store.snapshot(self.path),state)

    def test_reservation_and_independent_receipts(self):
        snap=store.snapshot(self.path)
        r=snap["records"][0]
        assistant.reserve(self.path, r, snap["revision"])
        assistant.mark(self.path, r, "message","已回执")
        assistant.mark(self.path, r, "picture","待核")
        state=store.snapshot(self.path)
        self.assertIsNone(state["records"][0]["application"])
        with self.assertRaises(Stop):
            assistant.reserve(self.path, r, state["revision"])
        assistant.mark(self.path, r, "formal","已回执","CV-A")
        row=store.snapshot(self.path)["records"][0]
        self.assertEqual(row["delivery"]["picture"],"待核")
        self.assertEqual(row["application"]["resume_version"],"CV-A")
        self.assertEqual(canonical(self.link+"?tracking=test"),self.link)
        self.assertFalse(canonical(self.link.replace(".com/",".com.example.invalid/")))

    def test_plans_are_frozen_expiring_and_revocable(self):
        today = dt.date.today().isoformat()
        self.edit("profile", profile={"skills":"奶茶","target":"茶饮师","experience":"制作奶茶"})
        self.edit("detail", recruiter="虚构招聘人", eligibility="符合")
        for scope in ("job","company"):
            self.edit("source", label=scope, evidence="虚构原文", url="https://example.invalid/"+scope,
                      as_of=today, subject="示例", scope=scope)
            sid = store.snapshot(self.path)["records"][0]["sources"][-1]["id"]
            self.edit("check",scope=scope,source_id=sid,subject="示例",checked_on=today,finding="已核实")
        session=assistant.Session(self.path)
        self.addCleanup(session.close)
        request=dict(ids=[1],revision=store.snapshot(self.path)["revision"])
        plan=session.receive("plan",request)
        self.assertFalse(plan["formal"])
        self.assertIn("奶茶",plan["items"][0]["message"])
        with self.assertRaises(Stop):
            session.receive("run",{"token":plan["token"]})
        session.plan["expiry"]=0
        with self.assertRaises(Stop):
            session.receive("run",{"token":plan["token"],"authorize":True})
        with self.assertRaises(Stop):
            session.receive("plan",dict(request,formal=True))
        plan=session.receive("plan",dict(request,formal=True,resume_version="V1"))
        session.receive("stop",{})
        with self.assertRaises(Stop):
            session.receive("run",{"token":plan["token"],"authorize":True})
        self.edit("profile", profile={"target":"茶饮师","experience":"本人会做奶茶","skills":"奶茶"})
        self.assertEqual(store.snapshot(self.path)["records"][0]["detail"]["eligibility"],"待核")

    def test_default_denies_delivery(self):
        session=assistant.Session(self.path)
        self.addCleanup(session.close)
        with self.assertRaises(Stop):
            session.receive("run",{"authorize":True})
        with self.assertRaises(Stop):
            session.receive("plan",dict(ids=[1],revision=store.snapshot(self.path)["revision"]))
        self.assertIsNone(store.snapshot(self.path)["records"][0]["delivery"])
