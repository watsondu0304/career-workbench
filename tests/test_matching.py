import json
from pathlib import Path
import sys
import unittest
import datetime as dt

SKILL = Path(__file__).resolve().parents[1] / "skills" / "career-workbench"
sys.path.insert(0, str(SKILL / "scripts"))
import career_fit as fit
import public_search as search


class Match(unittest.TestCase):
    def test_pay_units_and_ranges(self):
        for s, result in [
            ("25元/小时", ("CNY", "时", 25, 25)), ("每单7元", ("CNY", "单", 7, 7)),
            ("7元/单", ("CNY", "单", 7, 7)), ("时薪25元", ("CNY", "时", 25, 25)),
            ("USD 20/小时", ("USD", "时", 20, 20)), ("15000元/月", ("CNY", "月", 15000, 15000)),
            ("1.8万-2万元/月", ("CNY", "月", 18000, 20000)),
            ("2万-25000元/月", ("CNY", "月", 20000, 25000)),
            ("20-25K元/月", ("CNY", "月", 20000, 25000)),
            ("面议", None), ("12-18K", None), ("8元", None), ("2万-3元/月", None),
            ("20000-2.5万元/月", None), ("20/小时", None)]:
            self.assertEqual(fit.pay(s), result, s)

    def test_negation_and_job_claims(self):
        experience = "只做过备料，没有做过奶茶制作，也不会收银"
        self.assertEqual(fit.suggestions("餐饮茶饮", experience), ["备料"])
        row = dict(kind="job", role="茶饮师", city="示例城", employer="茶铺", sources=[],
                   detail={"jd": "需奶茶制作、收银与备料，须持健康证", "requirements": "健康证"})
        result = fit.evaluate(dict(industry="餐饮茶饮", target="茶饮师", experience=experience, skills="备料"), row)
        self.assertEqual(result["matched"], ["备料"])
        self.assertIn("收银", result["unconfirmed"])
        self.assertNotIn("健康证", result["greeting"])
        self.assertNotIn("收银", result["greeting"].split("。")[1])
        self.assertEqual(result["state"], "待核")

    def test_sector_and_fallback(self):
        batches = json.loads((SKILL / "assets/job-board/industries.json").read_bytes())["batches"]
        records = batches[0]["items"] + batches[1]["items"][:3]
        cases = [("餐饮茶饮", "备料"), ("配送物流", "路线规划"), ("工程建设", "工程验收"),
                 ("金融投研", "估值"), ("艺术保护", "釉色比对")]
        for r, (sector, skill) in zip(records, cases):
            r["detail"] = dict(jd=r["jd"], eligibility="符合", requirements=r.get("requirements", ""))
            for s in r["sources"]:
                s.update(as_of=dt.date.today().isoformat(), finding="已核实")
            p = dict(industry=sector, skills=skill, experience="我负责" + skill, target=r["role"],
                     region=r["city"], licenses=r.get("requirements", ""), keywords=skill)
            self.assertEqual(fit.suggestions(sector, p["experience"], skill), [skill])
            match = fit.evaluate(p, r)
            self.assertEqual(match["state"], "可复核")
            self.assertIn(skill, match["greeting"])
            self.assertIn(skill, match["resume"])
            self.assertGreater(match["score"], fit.evaluate({**p, "skills": "水彩"}, r)["score"])
            r["sources"][1]["subject"] += "分部"
            self.assertEqual(fit.evaluate(p, r)["state"], "待核")
            r["detail"]["eligibility"] = "不符合"
            self.assertIsNone(fit.evaluate(p, r)["score"])

    def test_pay_and_weights(self):
        r = dict(kind="job", role="配送", employer="示例", city="", sources=[],
                 detail={"salary": "6-8元/单", "jd": "配送", "eligibility": "符合"})
        p = dict(minimum="9", unit="单", skills="配送", target="配送")
        self.assertEqual(fit.evaluate(p, r)["state"], "不符合")
        self.assertEqual(fit.evaluate({**p, "unit":"时"}, r)["state"], "待核")
        self.assertIn("跨越", fit.evaluate({**p,"minimum":"7"}, r)["salary"])
        self.assertEqual(fit.evaluate({**p,"minimum":"4","weights":"100,0,0,0,0"}, r)["score"], 100)
        with self.assertRaises(ValueError):
            fit.profile({"weights": "1,1,1,1,2"})


class Search(unittest.TestCase):
    def test_jobs_and_employer_are_separate(self):
        def read(url):
            if url.endswith("/example"):
                return b'{"name":"Example Works"}'
            if "/search/page" in url:
                return b'{"pages":[{"title":"Example","key":"Example","excerpt":"<b>Studio</b>"}]}'
            return json.dumps({"jobs": [dict(title="Design engineer", location={"name": "East"},
                        content="&lt;p&gt;Design and test.&lt;/p&gt;", updated_at="2026-01-10T11:00:00Z",
                        internal_job_id=5, id=14, absolute_url="https://example.invalid/job/14")]}).encode()
        result = search.search({"source":"greenhouse","query":"engineer","city":"East","board":"example"}, read)
        job = result["items"][0]
        self.assertEqual(job["jd"], "Design and test.")
        self.assertEqual(job["sources"][0]["subject"], "Example Works")
        company = search.search({"source":"company","query":"example"}, read)["sources"][0]
        self.assertEqual(company["as_of"], "")
        self.assertEqual(company["subject"], "Example")

    def test_public_chinese_lead(self):
        tag = '<a href="https://www.shixiseng.com/intern/inn_demo?pcm=abc">工程&#xE234;</a>'
        items = search.search({"source":"shixiseng","query":"工程"}, lambda _: (tag*2).encode())["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["kind"], "lead")
        self.assertNotIn("?", items[0]["sources"][0]["url"])
        self.assertIn("待核", items[0]["role"])
        with self.assertRaises(ValueError):
            search.search({"source":"shixiseng","query":"工程"},lambda _: ("请完成验证"+tag).encode())
