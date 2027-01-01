"""Read-only public search. Fixed hosts, bounded responses, explicitly supplied queries."""
import datetime as dt
from html import unescape
from html.parser import HTMLParser
import json
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET

from board_store import string, fields, web_url
from career_fit import found, terms


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("公共来源发生跳转，请手动核对。")


def fetch(url):
    req = Request(url, headers={"User-Agent": "CareerWorkbench/1.2 (https://github.com/watsondu0304/career-workbench)"})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        data = response.read(12 * 1024 * 1024 + 1)
        if len(data) > 12 * 1024 * 1024:
            raise ValueError("返回过大，请缩小查询范围。")
        return data


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []

    def handle_data(self, data):
        self.text.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ("li", "div", "br", "p", "h1", "h2", "h3"):
            self.text.append("\n")


def plain(html):
    reader = Text()
    reader.feed(unescape(html or ""))
    return "\n".join(s.strip() for s in "".join(reader.text).splitlines() if s.strip())


def date(value):
    if isinstance(value, int):
        return dt.datetime.fromtimestamp(value, dt.timezone.utc).date().isoformat()
    return dt.date.fromisoformat(value[:10]).isoformat() if value else ""


def safe_link(link):
    if web_url({"url": link}, "url") and urlsplit(link).scheme == "https":
        return link
    raise ValueError("请核实来源网址。")


def employer(query, lang, read=fetch):
    host = "https://" + ("en" if lang == "en" else "zh") + ".wikipedia.org"
    data = json.loads(read(host + "/w/rest.php/v1/search/page?limit=6&q=" + quote(query, safe="")))
    results = []
    for item in data.get("pages", []):
        title = item["title"]
        results.append({"scope": "company", "label": "Wikipedia · " + title,
                        "subject": title, "evidence": plain(item.get("excerpt", "")) or title,
                        "url": host + "/wiki/" + quote(item["key"]), "as_of": "",
                        "observed": dt.date.today().isoformat()})
    return results


def web_leads(query, city, read):
    data = read("https://www.bing.com/search?format=rss&q=" + quote(" ".join([query, city, "招聘"]), safe=""))
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("搜索源格式异常。")
    for item in ET.fromstring(data).findall("./channel/item"):
        title = plain(item.findtext("title"))
        body = plain(item.findtext("description"))
        if not found(query, title + body) or (city and not found(city, title + body)):
            continue
        link = safe_link(item.findtext("link"))
        yield {"kind": "lead", "role": title[:230], "employer": "待核 · " + urlsplit(link).hostname,
               "posting_id": link[:240], "summary": body[:1000],
               "sources": [{"scope": "lead", "url": link, "label": "Bing · 搜索摘要",
                            "evidence": body[:2400] or title}]}


SXS_LINK = re.compile(r"https://www\.shixiseng\.com/intern/inn_[a-zA-Z0-9_-]{4,64}")
MASK = re.compile("[\ue000-\uf8ff\ufffd]|&#|[□�]")


def chinese_leads(query, city, read):
    url = "https://www.shixiseng.com/interns?keyword=" + quote(query, safe="")
    if city:
        url += "&city=" + quote(city, safe="")
    page = read(url).decode("utf-8")
    if re.search("请完成验证|访问频繁|请进行安全验证|请先登录|滑动验证", plain(page[:20000])):
        raise ValueError("请本人检查平台提示。")
    visited = set()
    for a in re.finditer(r'<a\s+[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        link = a[1].split("?")[0]
        if not SXS_LINK.fullmatch(link) or link in visited:
            continue
        visited.add(link)
        title = plain(a[2])
        if not title or MASK.search(title):
            title = "岗位名称待核 · " + link.rsplit("/", 1)[-1]
        yield {"kind": "lead", "role": title[:200], "employer": "待核 · 实习僧",
               "posting_id": link.rsplit("/", 1)[-1],
               "summary": "检索词 " + query + " · " + (city or "不限地区") + "。在单岗原文核对招聘主体、薪资与截止日期。",
               "sources": [{"scope": "lead", "url": link, "label": "实习僧 · 公开职位原文",
                            "evidence": "公开列表提供的单岗入口。标题、单位和有效期以原文为准。"}]}


def listings(source, query, city, board, read):
    if source == "shixiseng":
        yield from chinese_leads(query, city, read)
        return
    if source == "web":
        yield from web_leads(query, city, read)
        return
    if source == "arbeitnow":
        data = json.loads(read("https://www.arbeitnow.com/api/job-board-api"))["data"]
        entries = ((r["company_name"], r["title"], r["location"], r["url"], r.get("description"),
                    r.get("created_at"), r["slug"]) for r in data)
        label = "Arbeitnow"
    elif source == "greenhouse":
        if not re.fullmatch("[a-zA-Z0-9_-]{1,80}", board):
            raise ValueError("请填写雇主公开的 Greenhouse board token。")
        base = "https://boards-api.greenhouse.io/v1/boards/" + board
        name = json.loads(read(base))["name"]
        data = json.loads(read(base + "/jobs?content=true"))["jobs"]
        entries = ((name, r["title"], r["location"]["name"], r["absolute_url"], r.get("content"),
                    r.get("updated_at"), str(r["id"])) for r in data if r.get("internal_job_id"))
        label = "Greenhouse"
    else:
        raise ValueError("请选择公共来源。")
    for org, title, place, url, raw, when, code in entries:
        if not any(norm_in(t, title) for t in terms(query)) or (city and not norm_in(city, place)):
            continue
        jd = plain(raw)
        if not jd or len(jd) > 120000:
            continue
        yield {"kind": "job", "role": title, "employer": org, "city": place,
               "posting_id": (label + "-" + code)[:240], "posting_url": safe_link(url), "jd": jd,
               "sources": [{"scope": "job", "label": label, "subject": org, "url": url,
                            "as_of": date(when), "evidence": title + " · " + place + "\n" + jd[:220]}]}


def norm_in(t, text):
    return t.strip().casefold() in text.casefold()


def search(payload, read=fetch):
    query = string(fields(payload), "query", True, 140)
    source = string(payload, "source", True, 40)
    if source == "company":
        return {"sources": employer(query, payload.get("lang"), read)}
    city = string(payload, "city", limit=100)
    board = string(payload, "board", limit=80)
    items = []
    for item in listings(source, query, city, board, read):
        items.append(item)
        if len(items) == 25:
            break
    return {"items": items, "day": dt.date.today().isoformat(), "source": source}
