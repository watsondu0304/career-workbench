"""Visible-page adapters for a dedicated, interactive browser. No cookie access."""
import re
import time
from urllib.parse import quote, urlsplit

SITES = {
    "boss": ("www.zhipin.com", r"/job_detail/[a-zA-Z0-9_~-]+\.html",
             "https://www.zhipin.com/web/geek/job?query="),
    "liepin": ("www.liepin.com", r"/(?:job|a)/[a-zA-Z0-9_~-]+\.shtml",
               "https://www.liepin.com/zhaopin/?key="),
}
RULES = {
    "boss": (".job-primary .name h1, .job-primary .name, .job-banner h1, .job-title h1",
             ".sider-company .company-info a, .sider-company .company-name, .company-info .company-name, .job-company-name",
             ".job-sec-text, .job-detail-section .text, .job-detail .job-description",
             ".job-boss-info .name, .boss-info-attr .name, .job-boss-info h2",
             ".job-primary .text-city, .job-primary .city, .job-area",
             ".job-primary .salary, .job-banner .salary"),
    "liepin": (".job-title-box h1, .job-title-box .name, .job-title h1, h1",
               ".company-info .name, .company-name, .company-info-box .name, .company-card .name",
               ".job-intro-content, .job-description, .job-intro-container .content, .job-detail-content",
               ".recruiter-name, .recruiter-info .name, .recruiter-card .name",
               ".job-properties .city, .job-title-box .city, .work-place",
               ".job-salary, .job-title-box .salary"),
}
BLOCK = re.compile("安全验证|请.{0,4}验证|人机验证|请完成拼图|拖动.{0,10}滑块|访问.{0,4}频繁|操作频繁|"
                   "账号异常|请先登录|请扫码登录|登录后.{0,6}沟通|网络异常|发送失败|重试发送|职位已关闭|"
                   "职位已下线|招聘已结束|已停止招聘|岗位已关闭|补充问题|captcha|access denied", re.I)
CONTACT = re.compile(r"^(立即沟通|立即联系|聊一聊)$")
APPLY = re.compile(r"^(投递简历|立即投递|立即申请|申请职位)$")
DONE = re.compile(r"^(投递成功|简历已投递|已投递|已申请|申请成功)$")
PRIOR = re.compile(r"^(已沟通|继续沟通|继续聊天|已发简历|继续聊|已投递|已申请|投递成功|已联系)$")
CHAT = ".chat-conversation, .chat-panel, .chat-dialog, .im-dialog, .chat-wrap, .chat-window, .chat-container"
OUT = ".message-item.self, .message-item.me, .message-right, .message-sent, .item-myself, .msg-self, .message-my"
RECEIPT = re.compile(r"^(已读|已送达|已发送|送达|未读|发送成功)$")


class Stop(ValueError):
    pass


def origin(url):
    try:
        u = urlsplit(url)
        if u.scheme == "https" and not re.search(r"[\s\\@]", url):
            for code, (host, _, _) in SITES.items():
                if u.netloc.lower() in (host, host[4:]):
                    return code
    except ValueError:
        pass
    return ""


def canonical(url):
    code = origin(url)
    if code:
        host, pattern, _ = SITES[code]
        if re.fullmatch(pattern, urlsplit(url).path):
            return "https://" + host + urlsplit(url).path
    return ""


def visible(loc):
    return [n for n in loc.all() if n.is_visible()]


def one(loc, hint):
    nodes = visible(loc)
    if len(nodes) != 1:
        raise Stop(hint + "不唯一或不可见，已停止。")
    return nodes[0]


def field(page, selector):
    for part in selector.split(", "):
        values = {n.inner_text().strip() for n in visible(page.locator(part))}
        if len(values) == 1:
            return values.pop()
    return ""


def guard(page, site, stop):
    if stop.is_set():
        raise Stop("本轮已停止。请核对已发生的操作。")
    if not site or origin(page.url) != site:
        raise Stop("页面已切换，停止并核对网址。")
    if (BLOCK.search(page.locator("body").inner_text(timeout=3000))
            or visible(page.locator('iframe[src*="captcha"], .geetest_panel, .captcha, .verify-dialog, .login-dialog'))):
        raise Stop("页面要求验证、暂不可用或职位已结束。请本人处理后再开始。")


def read(page, site, stop):
    guard(page, site, stop)
    link = canonical(page.url)
    if not link:
        raise Stop("请打开职位详情页。")
    title, company, jd, recruiter, city, salary = (field(page, s) for s in RULES[site])
    if not (title and company and jd and len(jd) >= 12) or re.search("展开全部|展开完整|展开全文", jd):
        raise Stop("无法核实主体、职位或完整 JD，请查看原文。")
    if visible(page.get_by_text(re.compile(r"^(展开全部|展开全文|展开完整职位描述)$"))):
        raise Stop("请展开完整 JD 后再读取。")
    return dict(kind="job", employer=company, role=title, posting_url=link, posting_id=site + "-" +
                link.split("/")[-1].split(".")[0], jd=jd, recruiter=recruiter, city=city, salary=salary)


def compare(live, r):
    for name in ("role", "employer", "posting_url", "city"):
        if live[name] != r[name]:
            raise Stop("岗位、地区或主体发生变化，请重新核实。")
    for name in ("jd", "recruiter", "salary"):
        if live[name] != r["detail"].get(name, ""):
            raise Stop("招聘人、薪资或 JD 已更新，请重新核实。")
    if not live["recruiter"]:
        raise Stop("招聘人待核。")


def chat_for(page, r, stop):
    site = origin(r["posting_url"])
    guard(page, site, stop)
    path = urlsplit(page.url).path
    if canonical(page.url) != r["posting_url"] and not re.fullmatch(
            r"/(?:web/geek/chat|chat|im|message|userchat|c/message|c/chat)(?:/.*)?", path):
        raise Stop("无法识别当前会话。")
    for sel in CHAT.split(", "):
        if visible(page.locator(sel)):
            box = one(page.locator(sel), "当前对话")
            break
    else:
        raise Stop("未找到独立对话区域。")
    header = one(box.locator(".chat-header, .conversation-header, .chat-title, .im-header"), "对话身份")
    labels = [x.strip() for x in re.split(r"[\n·|丨]", header.inner_text())]
    if not all(v in labels for v in (r["role"], r["employer"], r["detail"]["recruiter"])):
        raise Stop("会话中无法逐项确认雇主、职位和招聘人。")
    linked = [canonical(a.get_attribute("href") or "") for a in header.locator("a[href]").all()]
    if canonical(page.url) != r["posting_url"] and r["posting_url"] not in linked:
        raise Stop("聊天窗口缺少目标单岗原文。")
    return box


def receipt(box, message=None):
    rows = visible(box.locator(OUT))
    if not rows:
        return False
    last = rows[-1]
    if not visible(last.get_by_text(RECEIPT)):
        return False
    if message is None:
        return len(visible(last.locator("img:not(.avatar)"))) == 1
    return bool(visible(last.get_by_text(message, exact=True)))


def until(check, stop, limit=8):
    end = time.monotonic() + limit
    while time.monotonic() < end and not stop.is_set():
        if check():
            return
        stop.wait(0.35)
    raise Stop("未收到明确回执或已停止。请到原平台核实，本岗保留保护锁。")


class Browser:
    def __init__(self, stop):
        self.stop = stop
        self.engine = self.browser = self.page = None

    def close(self):
        if self.engine:
            try:
                if self.browser:
                    self.browser.close()
            finally:
                self.engine.stop()
                self.engine = self.page = self.browser = None

    def start(self, site, query, channel):
        if site not in SITES or channel not in ("chrome", "msedge"):
            raise Stop("请选择支持的平台和浏览器。")
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise Stop("请在所用 Python 环境安装 playwright，并准备 Edge 或 Chrome。") from None
        self.close()
        self.engine = sync_playwright().start()
        self.browser = self.engine.chromium.launch(channel=channel, headless=False)
        self.page = self.browser.new_page()
        self.page.set_default_timeout(4500)
        self.page.goto(SITES[site][2] + quote(query, safe=""), wait_until="domcontentloaded", timeout=25000)

    def goto(self, link):
        if not canonical(link) or not self.page or self.page.is_closed() or self.stop.is_set():
            raise Stop("请先打开本轮独立窗口，核对平台和职位。")
        self.page.goto(link, wait_until="domcontentloaded", timeout=25000)
        self.page.locator(RULES[origin(link)][2]).first.wait_for(state="visible", timeout=7500)
        if canonical(self.page.url) != link:
            raise Stop("原文链接已变化。")

    def capture(self, limit):
        if not self.browser or not self.browser.is_connected():
            raise Stop("请先打开平台并在独立窗口中完成登录。")
        pages = self.page.context.pages
        if not pages:
            raise Stop("请重新打开平台。")
        self.page = pages[-1]
        page = self.page
        site = origin(page.url)
        guard(page, site, self.stop)
        if canonical(page.url):
            yield read(page, site, self.stop)
            return
        if not re.match(r"^/(web/geek/(job|jobs|recommend)|zhaopin|jobs|search|job-search|job_detail)(/|$)", urlsplit(page.url).path):
            raise Stop("请打开搜索结果或具体岗位。")
        seen = set()
        other = page.context.new_page()
        other.set_default_timeout(4500)
        self.page = other
        try:
            while True:
                guard(page, site, self.stop)
                links = []
                for anchor in visible(page.locator('a[href*="/job_detail/"],a[href*="/job/"],a[href*="/a/"]')):
                    url = canonical(anchor.evaluate("e=>e.href"))
                    if url and origin(url) == site and url not in seen and url not in links:
                        links.append(url)
                if not links:
                    if not seen:
                        raise Stop("没有可见的职位直链，请打开具体岗位。")
                    return
                for link in links:
                    if limit and len(seen) >= limit:
                        return
                    if seen and self.stop.wait(7):
                        raise Stop("已暂停。")
                    guard(page, site, self.stop)
                    self.goto(link)
                    seen.add(link)
                    yield read(other, site, self.stop)
                if limit or self.stop.wait(7):
                    return
                guard(page, site, self.stop)
                buttons = visible(page.get_by_text(re.compile("^(下一页|加载更多|查看更多职位)$")))
                if len(buttons) > 1:
                    raise Stop("有多个翻页入口，请核对。")
                if buttons:
                    nxt = buttons[0]
                    if not nxt.is_enabled() or nxt.get_attribute("aria-disabled") == "true":
                        return
                    target = nxt.evaluate("e=>e.closest('a')?.href || ''")
                    if target and origin(target) != site:
                        raise Stop("翻页目标不确定。")
                    nxt.click()
                else:
                    page.mouse.wheel(0, 1000)
                page.wait_for_timeout(1800)
                if canonical(page.url) or not re.match(r"^/(web/geek/(job|jobs|recommend)|zhaopin|jobs|search|job-search|job_detail)(/|$)", urlsplit(page.url).path):
                    raise Stop("页面不再是可识别的列表，筛选结束。")
        finally:
            self.page = page
            if not other.is_closed():
                other.close()

    def deliver(self, r, text, png, formal, reserve, mark):
        link = r["posting_url"]
        site = origin(link)
        if not self.page or self.page.is_closed() or site != origin(self.page.url):
            raise Stop("请先在独立窗口核对目标平台。")
        self.goto(link)
        page = self.page
        compare(read(page, site, self.stop), r)
        if visible(page.get_by_text(PRIOR)) or visible(page.locator(CHAT)):
            raise Stop("已有会话或投递记录，请本人检查。")
        open_chat = one(page.get_by_text(CONTACT), "沟通入口")
        if formal:
            one(page.get_by_text(APPLY), "正式投递入口")
        count = len(page.context.pages)
        guard(page, site, self.stop)
        reserve()
        open_chat.click()
        page.wait_for_timeout(900)
        if len(page.context.pages) > count:
            if len(page.context.pages) != count + 1:
                raise Stop("出现多个新窗口。")
            chat = page.context.pages[-1]
        else:
            chat = page
        box = chat_for(chat, r, self.stop)
        if visible(box.locator(OUT + ", .message-item, .message-left, .message-in, .history-message")):
            raise Stop("已存在对话或平台自动消息，请核实。")
        editor = one(box.locator('textarea, [contenteditable="true"]'), "消息输入框")
        if editor.evaluate("e=>(e.value||e.innerText||'').trim()"):
            raise Stop("输入框已有草稿。")
        editor.fill(text)
        box = chat_for(chat, r, self.stop)
        if (visible(box.locator(OUT)) or editor.evaluate("e=>(e.value||e.innerText||'').trim()") != text):
            raise Stop("发送前内容或会话发生变化。")
        one(box.get_by_text("发送", exact=True), "发送按钮").click()
        until(lambda: receipt(chat_for(chat, r, self.stop), text), self.stop)
        mark("message", "已回执")
        if png:
            box = chat_for(chat, r, self.stop)
            upload = box.locator('input[type="file"][accept*="image"]')
            if upload.count() != 1 or len(visible(box.locator(OUT))) != 1:
                raise Stop("无法核实图片入口或会话已变化。")
            mark("picture", "待核")
            chat_for(chat, r, self.stop)
            upload.set_input_files({"name": "resume.png", "mimeType": "image/png", "buffer": png})
            def confirmed():
                box = chat_for(chat, r, self.stop)
                return len(visible(box.locator(OUT))) == 2 and receipt(box)
            until(confirmed, self.stop)
            mark("picture", "已回执")
        if formal:
            compare(read(page, site, self.stop), r)
            if visible(page.get_by_text(DONE)):
                raise Stop("页面已显示已投递，请本人核实。")
            button = one(page.get_by_text(APPLY), "正式投递入口")
            mark("formal", "待核")
            guard(page, site, self.stop)
            button.click()
            def confirmed_formal():
                compare(read(page, site, self.stop), r)
                return len(visible(page.get_by_text(DONE))) == 1
            until(confirmed_formal, self.stop)
            mark("formal", "已回执")
