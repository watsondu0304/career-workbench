"""Run from the repository root with python -B -m unittest discover -s tests."""

import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "career-workbench"
sys.path.insert(0, str(SKILL / "scripts"))
import board_store as store


def opening(**overrides):
    row = {"kind": "job", "employer": "示例工坊", "role": "运营实习生", "city": "东区",
           "campaign": "春季", "sources": [{"label": "虚构截图", "evidence": "职责是运营分析。"}]}
    return dict(row, **overrides)


def batch(*records, day="2025-03-10", label="上午"):
    return {"batches": [{"day": day, "batch": label, "items": list(records)}]}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db = Path(self.folder.name) / "career-board.sqlite3"
        store.initialize(self.db)
        self.demo = json.loads((SKILL / "assets/job-board/example.json").read_text(encoding="utf-8"))

    def view(self):
        return store.snapshot(self.db)

    def edit(self, action, ident, **data):
        store.edit(self.db, {"revision": self.view()["revision"], "id": ident, "action": action, **data})

    def test_repeated_import_reuses_posting_across_batches_and_days(self):
        store.import_batches(self.db, self.demo)
        first = self.view()
        self.assertEqual(len(first["records"]), 3)
        east, west, lead = first["records"]
        self.assertEqual(len(east["sources"]), 2)
        self.assertEqual([a["day"] for a in east["appearances"]], ["2025-03-11", "2025-03-10"])
        self.assertEqual(east["posting_id"], west["posting_id"])
        self.assertNotEqual(east["id"], west["id"])
        self.assertEqual(lead["kind"], "lead")
        store.import_batches(self.db, self.demo)
        self.assertEqual(first, self.view())

    def test_employer_posting_link_enriches_a_unique_record(self):
        url = "https://careers.example.invalid/jobs?id=17"
        store.import_batches(self.db, batch(opening(posting_url=url, team="")))
        first = self.view()["records"][0]["id"]
        self.edit("decision", first, decision="keep")
        store.import_batches(self.db, batch(opening(posting_url=url + "&utm_source=demo",
                             team="经营组", role="经营分析实习", posting_id="Q-17"), day="2025-03-11"))
        records = self.view()["records"]
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["id"], records[0]["decision"], records[0]["team"],
                          records[0]["posting_id"]), (first, "keep", "经营组", "Q-17"))
        store.import_batches(self.db, batch(opening(posting_url=url, posting_id="Q-17", city="西区"),
                                            opening(posting_url=url, posting_id="Q-17", campaign="秋季")))
        self.assertEqual(len(self.view()["records"]), 3)

    def test_distinct_requisitions_and_ambiguous_import_are_atomic(self):
        store.import_batches(self.db, batch(opening(), opening(posting_id="X1")))
        self.assertEqual(self.view()["records"][0]["posting_id"], "X1")
        store.import_batches(self.db, batch(opening(posting_id="X2")))
        prior = self.view()
        with self.assertRaises(ValueError):
            store.import_batches(self.db, batch(opening(role="另一职务"), opening()))
        self.assertEqual(self.view(), prior)
        with self.assertRaises(ValueError):
            store.import_batches(self.db, batch(opening(role="新增职务"), opening(sources=[])))
        self.assertEqual(self.view(), prior)

    def test_same_code_can_refer_to_two_documented_roles(self):
        one = opening(posting_id="A", posting_url="https://careers.example.invalid/role/one")
        two = opening(posting_id="A", role="库存分析", posting_url="https://careers.example.invalid/role/two")
        store.import_batches(self.db, batch(one, two))
        self.assertEqual(len(self.view()["records"]), 2)
        store.import_batches(self.db, batch(two, one, day="2025-03-12"))
        self.assertEqual([len(r["appearances"]) for r in self.view()["records"]], [2, 2])

    def test_cli_import_persists_in_the_selected_directory(self):
        command = [sys.executable, "-B", str(SKILL / "scripts/job_board.py"),
                   "--data-dir", self.folder.name, "--import-file", str(SKILL / "assets/job-board/example.json")]
        for _ in range(2):
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertIn("3 distinct records", result.stdout)
        self.assertEqual(len(self.view()["records"]), 3)

    def test_discovery_does_not_set_choice_or_confirm_submission(self):
        store.import_batches(self.db, batch(opening(decision="hide", application={"confirmed": True})))
        record = self.view()["records"][0]
        self.assertEqual(record["decision"], "open")
        self.assertIsNone(record["application"])
        source = record["sources"][0]
        self.edit("check", record["id"], source_id=source["id"], checked_on="2025-03-11", finding="地点已核。")
        before = self.view()
        store.import_batches(self.db, batch(opening()))
        self.assertEqual(self.view(), before)
        with self.assertRaises(ValueError):
            self.edit("check", record["id"], source_id=999, checked_on="2025-03-12", finding="未确认。")
        self.assertEqual(self.view(), before)

    def test_confirmation_is_per_posting_and_freezes_submitted_version(self):
        store.import_batches(self.db, self.demo)
        east, west, lead = [r["id"] for r in self.view()["records"]]
        self.edit("resume", east, resume_version="准备-v2.pdf")
        with self.assertRaises(ValueError):
            self.edit("apply", east, confirmed=False)
        with self.assertRaises(ValueError):
            self.edit("apply", lead, confirmed=True)
        self.assertTrue(all(r["application"] is None for r in self.view()["records"]))
        self.edit("apply", east, confirmed=True, resume_version="递交-v1.pdf")
        self.edit("apply", east, confirmed=True, resume_version="递交-v1.pdf")
        self.edit("resume", east, resume_version="准备-v3.pdf")
        with self.assertRaises(store.Conflict):
            self.edit("apply", east, confirmed=True, applied_on="2025-03-11", resume_version="准备-v3.pdf")
        saved = self.view()["records"][0]["application"]
        self.assertEqual((saved["resume_version"], saved["applied_on"], saved["confirmed_on"]),
                         ("递交-v1.pdf", "", dt.date.today().isoformat()))
        self.edit("amend", east, confirmed=True, applied_on="2025-03-11", resume_version="递交-v1.pdf")
        store.initialize(self.db)
        records = {r["id"]: r for r in self.view()["records"]}
        self.assertEqual(records[east]["application"]["applied_on"], "2025-03-11")
        self.assertEqual(records[east]["application"]["confirmed_on"], saved["confirmed_on"])
        self.assertIsNone(records[west]["application"])

    def test_concurrent_import_and_stale_edits(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            for result in [pool.submit(store.import_batches, self.db, self.demo) for _ in range(2)]:
                result.result()
        view = self.view()
        self.assertEqual(len(view["records"]), 3)
        item = {"revision": view["revision"], "id": view["records"][0]["id"], "action": "decision"}
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(store.edit, self.db, dict(item, decision=d)) for d in ("hide", "keep")]
        errors = [future.exception() for future in futures]
        self.assertEqual(errors.count(None), 1)
        self.assertEqual(sum(isinstance(error, store.Conflict) for error in errors), 1)
        self.assertIn(self.view()["records"][0]["decision"], ("keep", "hide"))


if __name__ == "__main__":
    unittest.main()
