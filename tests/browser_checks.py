"""Optional Chrome regression on loopback and strictly intercepted, fictional recruiting pages."""
import base64
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from PIL import Image
from playwright.sync_api import sync_playwright

SKILL = Path(__file__).resolve().parents[1] / "skills/career-workbench"
sys.path.insert(0, str(SKILL / "scripts"))
import assistant_round
import platform_pages as pages


def images():
    im = Image.new("RGB", (800, 1100), "white")
    for fmt in ["PNG", "JPEG", "WEBP", "PDF", "multi"]:
        stream = io.BytesIO()
        if fmt == "multi":
            im.save(stream, format="PDF", save_all=True, append_images=[im])
        else:
            im.save(stream, format=fmt)
        try:
            png = assistant_round.picture({"data":base64.b64encode(stream.getvalue()).decode()})
            assert fmt != "multi" and png.startswith(b"\x89PNG")
        except pages.Stop:
            if fmt != "multi":
                raise


def board(browser, screenshot):
    with tempfile.TemporaryDirectory() as root:
        cmd = [sys.executable,"-B","-X","utf8",str(SKILL/"scripts/job_board.py"),"--data-dir",root]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
        try:
            url = p.stdout.readline().strip()
            assert url.startswith("http://127.0.0.1:")
            page = browser.new_page(viewport={"width":1300,"height":910})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_default_timeout(4500)
            page.goto(url)
            page.locator("#onboard").wait_for()
            page.locator("#profile").click()
            page.get_by_label("行业 · 可直接").fill("艺术保护")
            page.get_by_label("目标职位").fill("陶瓷修复师")
            page.get_by_label("我实际做过").fill("我负责釉色比对")
            page.get_by_label("补充行业关键词").fill("釉色比对")
            page.get_by_text("从经历提取待确认技能").click()
            page.get_by_role("button", name="釉色比对", exact=True).click()
            page.locator("#save").click()
            page.locator("#editor").wait_for(state="hidden")
            page.locator("#manual").click()
            page.get_by_label("招聘主体").fill("示例工作室")
            page.get_by_label("职位名称").fill("陶瓷修复师")
            page.get_by_label("完整 JD").fill("负责釉色比对与修复台账整理。")
            page.locator("#save").click()
            page.locator("#list .record").wait_for()
            page.get_by_role("button",name="留意",exact=True).click()
            page.wait_for_function("document.querySelector('#list').innerText.includes('留意')")
            page.locator("#sample").click()
            page.locator("#demo-hint").wait_for()
            assert page.locator("#desk-tab").is_disabled()
            assert page.locator("#list .record").count()==5
            assert "示例工作室" not in page.locator("body").inner_text()
            if screenshot:
                page.locator("#profile").click()
                for label,value in [("行业 · 可直接","餐饮茶饮"),("目标职位","茶饮师"),("意向地区","示例城"),
                                    ("我实际做过","门店实习期间，我按配方制作奶茶，负责备料和食品安全检查。"),
                                    ("本人确认的技能","奶茶制作，备料，食品安全"),("持有证照","健康证"),
                                    ("能接受的排班","轮班"),("薪资底线","20")]:
                    page.get_by_label(label).fill(value)
                page.get_by_label("计薪口径").select_option("时")
                page.locator("#save").click()
                page.locator("#editor").wait_for(state="hidden")
                page.get_by_text("核对岗位与重评",exact=True).click()
                page.get_by_label("本人已核对").select_option("符合")
                page.locator("#save").click()
                page.locator("#editor").wait_for(state="hidden")
                page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=screenshot)
            page.locator("#sample").click()
            page.locator("#demo-hint").wait_for(state="hidden")
            assert "示例工作室" in page.locator("#list").inner_text()
            assert "留意" in page.locator("#list").inner_text()
            page.reload()
            page.locator("#list .record").wait_for()
            assert "留意" in page.locator("#list").inner_text()
            page.locator("#desk-tab").click()
            assert page.locator("#mode").input_value()==""
            page.locator("#picture").set_input_files({"name":"fiction.png","mimeType":"image/png",
                "buffer":base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+lm9sAAAAASUVORK5CYII=")})
            page.locator("#preview").wait_for()
            page.set_viewport_size({"width":390,"height":844})
            for tab in ["find","board","desk","ledger","backup"]:
                page.locator("#"+tab+"-tab").click()
                assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), tab
            assert not errors, errors
            page.close()
        finally:
            p.terminate()
            p.wait(timeout=10)
    print("OK: profile, manual entry, history, demo separation, mobile, preview")


def fixture(site, blocked=False):
    body = ("""<div class="job-primary"><div class="name"><h1>工程师</h1></div>
      <span class="text-city">示例城</span><span class="salary">月薪15000元</span></div>
      <div class="sider-company"><span class="company-name">示例工坊</span></div>
      <div class="job-boss-info"><span class="name">示例招聘人</span></div>
      <div class="job-sec-text">负责图纸复核、施工资料整理和工程验收</div>""" if site=="boss" else
      """<h1>工程师</h1><div class="company-name">示例工坊</div><div class="recruiter-name">示例招聘人</div>
      <div class="job-intro-content">负责图纸复核、施工资料整理和工程验收</div>""")
    return '<meta charset="UTF-8">'+body+("安全验证" if blocked else "")+"""
      <button onclick="chat.hidden=false">立即沟通</button>
      <button onclick="this.innerText='投递成功'">投递简历</button>
      <div class="chat-panel" id="chat" hidden>
        <div class="chat-header">工程师 · 示例工坊 · 示例招聘人</div>
        <textarea id="msg"></textarea>
        <button onclick="push(msg.value)">发送</button>
        <input type="file" accept="image/png" onchange="push('')">
      </div>
      <script>
        function push(t){
          const line=document.createElement('div');line.className='message-right';
          const entry=document.createElement(t?'span':'img');
          if(t) entry.innerText=t; else {entry.width=24;entry.height=24;}
          const receipt=document.createElement('span');receipt.innerText='已送达';
          line.append(entry,receipt);chat.append(line);
        }
      </script>"""


def platform(browser,site):
    app=pages.Browser(threading.Event())
    app.browser=browser
    context=browser.new_context(service_workers="block")
    page=context.new_page()
    app.page=page
    link="https://www.zhipin.com/job_detail/example.html" if site=="boss" else "https://www.liepin.com/job/100001.shtml"
    listing="https://www.zhipin.com/web/geek/job" if site=="boss" else "https://www.liepin.com/zhaopin/"
    def route(req):
        u=req.request.url
        if u==listing:
            return req.fulfill(content_type="text/html",body=f'<a href="{link}">One</a><a href="{link}?a=1">Two</a>')
        if u==link:
            return req.fulfill(content_type="text/html",body=fixture(site))
        return req.abort()
    context.route("**/*",route)
    page.goto(listing)
    rows=list(app.capture(0))
    assert len(rows)==1
    row=rows[0]
    row["detail"]=dict(row)
    events=[]
    app.deliver(row,"示例问候",b"offline",True,lambda:events.append("lock"),lambda k,v:events.append((k,v)))
    assert events==["lock",("message","已回执"),("picture","待核"),("picture","已回执"),
                    ("formal","待核"),("formal","已回执")],events
    page.set_content(fixture(site, True))
    try:
        pages.read(page,site,app.stop)
        raise AssertionError("verification")
    except pages.Stop:
        pass
    row["detail"]["recruiter"]="其他人"
    try:
        app.deliver(row,"示例问候",None,False,lambda:events.append("unexpected"),lambda *a:None)
        raise AssertionError("identity")
    except pages.Stop:
        assert "unexpected" not in events
    context.close()
    print("OK: intercepted",site,"list deduplication, no-new stop, delivery receipts, verification and recipient guard")


if __name__=="__main__":
    images()
    print("OK: three image formats, single-page PDF and multi-page rejection")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        board(browser,sys.argv[1] if len(sys.argv)>1 else None)
        for site in ("boss","liepin"):
            platform(browser,site)
        browser.close()
