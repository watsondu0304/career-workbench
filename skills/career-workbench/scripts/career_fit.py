"""Transparent, local matching. Candidate claims come only from confirmed fields."""
import datetime as dt
import re
import unicodedata

PROFILES = {
    "餐饮茶饮": "奶茶制作,备料,食品安全,食安,收银,清洁消毒,库存盘点,门店服务,配方,出杯",
    "配送物流": "外卖配送,路线规划,日单量,成本核算,骑行,分拣,准时率,异常订单,配送成本",
    "工程建设": "施工管理,工程验收,安全交底,图纸,项目管理,工期,质量控制,工程量,CAD,BIM,建造师",
    "金融投研": "财务建模,行业研究,投研,尽职调查,财务报表,估值,现金流,研报,可比公司,风险管理",
}
FIELDS = ("industry", "target", "region", "experience", "skills", "preferences", "licenses",
          "shifts", "minimum", "unit", "currency", "keywords", "avoid", "weights")
UNITS = ("时", "日", "月", "年", "单")
DEFAULT = (45, 20, 15, 10, 10)


def norm(x):
    return " ".join(unicodedata.normalize("NFKC", x).casefold().split())


def terms(value):
    return list(dict.fromkeys(t.strip() for t in re.split("[,，;；、|\n]+", value) if t.strip()))


def found(token, text):
    token, text = norm(token), norm(text)
    if not token:
        return False
    if token.isascii():
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])", text))
    return token in text


def profile(data):
    if not isinstance(data, dict):
        raise ValueError("请填写个人资料。")
    result = {}
    for k in FIELDS:
        v = data.get(k, "")
        if not isinstance(v, str) or len(v) > (8000 if k == "experience" else 500) or "\x00" in v:
            raise ValueError("资料格式错误或过长。")
        result[k] = v.strip()
    if result["minimum"] and not re.fullmatch(r"\d{1,8}(?:\.\d{1,2})?", result["minimum"]):
        raise ValueError("薪资底线请填非负数。")
    if result["minimum"] and result["unit"] not in UNITS:
        raise ValueError("请指定薪资口径。")
    if result["weights"]:
        w = terms_weights(result["weights"])
        if len(w) != 5 or sum(w) != 100:
            raise ValueError("五项权重须为非负整数，合计 100。")
    if len(terms(result["skills"] + "," + result["keywords"])) > 60:
        raise ValueError("请选取最多 60 项技能与岗位关键词。")
    return result


def terms_weights(value):
    if not value:
        return DEFAULT
    if not re.fullmatch(r"\d{1,3}([,，]\s*\d{1,3}){4}", value):
        raise ValueError("请用逗号分隔五个整数。")
    return tuple(int(v) for v in re.split("[,，]", value))


def affirmed(word, text):
    for phrase in re.split("[，,。；;！!\n]", text):
        if (found(word, phrase) and not re.search(
                r"没有|从未|未做|暂无|不(?:会|能|熟|懂|具备|负责|包含|涉及)|缺乏|未曾|无经验|尚未|没做|未掌握|未接触|未参与|不能|并非|未学"
                r"|打算|计划学习|希望学|不会做|\b(?:no|never|not|without|cannot|can't|don't)\b", phrase, re.I)):
            return True
    return False


def suggestions(industry, experience, keywords=""):
    vocab = terms(PROFILES.get(industry, "") + "," + keywords)
    # Suggest only words in the candidate's narrative. Confirmation is a separate edit.
    return [w for w in vocab if affirmed(w, experience)]


def pay(value):
    s = norm(value).replace(" ", "")
    s = re.sub(r"^每(小时|时|天|日|月|年|单)(.+)$", r"\2/\1", s)
    s = re.sub(r"^(时|日|月|年)薪(.+)$", r"\2/\1", s)
    s = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", s)
    m = re.fullmatch(r"(人民币|cny|rmb|¥|usd|\$|eur|€)?(\d+(?:\.\d+)?)([k千万]?)"
                     r"(?:[-~–—至](\d+(?:\.\d+)?)([k千万]?))?(元|美元|欧元)?"
                     r"(?:[/每](小时|时|天|日|月|年|单))?(?:[·×*]\d+薪)?", s)
    if not m:
        return None
    prefix, low, a, high, b, suffix, unit = m.groups()
    currency = {"usd": "USD", "$": "USD", "eur": "EUR", "€": "EUR"}.get(prefix, "CNY")
    if prefix and suffix and currency != {"美元": "USD", "欧元": "EUR", "元": "CNY"}[suffix]:
        return None
    if suffix in ("美元", "欧元"):
        currency = "USD" if suffix == "美元" else "EUR"
    if not unit or not (prefix or suffix or a in ("千", "万") or b in ("千", "万")):
        return None
    unit = {"天": "日", "小时": "时"}.get(unit, unit)
    def amount(n, scale):
        return float(n) * {"": 1, "k": 1000, "千": 1000, "万": 10000}[scale]
    if high and a and not b and float(high) < 1000:
        return None
    if high and b and not a and float(low) >= 1000:
        return None
    lo = amount(low, a or b or "")
    hi = amount(high, b or "") if high else lo
    return (currency, unit, lo, hi) if 0 <= lo <= hi < 1e10 else None


def dated(source, employer):
    try:
        age = (dt.date.today() - dt.date.fromisoformat(source["as_of"])).days
    except (KeyError, ValueError, TypeError):
        return False
    return (0 <= age <= 120 and source.get("url") and source.get("finding")
            and not re.search("待核|未核|未证实|不符|矛盾|冲突|过期|已关闭|已结束|无法确认|不能确认|存疑|不一致|不确定", source["finding"])
            and norm(source.get("subject", "")) == norm(employer))


def evaluate(person, row):
    p = profile(person)
    detail = row.get("detail", {})
    jd = detail.get("jd", "")
    text = row["role"] + "\n" + jd
    hard, missing, notes = [], [], []
    if not p["target"] or not p["experience"] or not p["skills"]:
        missing.append("补充方向、真实经历和本人确认的技能")
    if not jd:
        missing.append("缺完整 JD")
    if row["kind"] != "job":
        missing.append("核实具体岗位")
    if any(found(x, text) for x in terms(p["avoid"])):
        hard.append("命中主动排除词")
    if detail.get("eligibility") == "不符合":
        hard.append("已核实硬条件不符")
    elif detail.get("eligibility") != "符合":
        missing.append("逐岗核实学历、年限、证照及其他硬条件")
    if detail.get("requirements"):
        for req in terms(detail["requirements"]):
            if norm(req) not in {norm(i) for i in terms(p["licenses"] + "," + p["skills"])}:
                missing.append("必备条件待证实 · " + req)
    if p["shifts"]:
        if not detail.get("shift"):
            missing.append("排班待核")
        elif not any(found(t, detail["shift"]) for t in terms(p["shifts"])):
            missing.append("核对排班 · " + detail["shift"])
    for line in re.split("[。\n；]", jd):
        if re.search(r"必须|须持|硬性|持有|至少|必备|以上经验|years? of experience|required", line, re.I):
            notes.append("原文条件 · " + line.strip()[:150])
            if len(notes) == 5:
                break
    skills = terms(p["skills"])
    matched = [w for w in skills if affirmed(w, text) and affirmed(w, w)
               and (not found(w, p["experience"]) or affirmed(w, p["experience"]))]
    vocab = terms(",".join([PROFILES.get(p["industry"], ""), p["keywords"], p["skills"]]))
    needs = [w for w in vocab if found(w, text)]
    unknown = [w for w in needs if norm(w) not in {norm(v) for v in matched}]
    if not matched:
        missing.append("缺少与本岗直接对应的已确认技能")
    target = any(found(t, row["role"]) for t in terms(p["target"]))
    if not target:
        missing.append("核实岗位方向")
    region = any(found(t, row["city"]) for t in terms(p["region"]))
    if p["region"] and not region:
        missing.append("工作地区待核")
    preferences = terms(p["preferences"])
    pref = [w for w in preferences if found(w, text)]
    money, salary_note = pay(detail.get("salary", "")), "未设薪资底线"
    if p["minimum"]:
        currency, unit = p["currency"] or "CNY", p["unit"]
        if not money or money[:2] != (currency, unit):
            salary_note = "薪资缺失或币种、计薪单位不同"
            missing.append(salary_note)
        elif money[3] < float(p["minimum"]):
            salary_note = "上限低于底线"
            hard.append(salary_note)
        elif money[2] < float(p["minimum"]):
            salary_note = "区间跨越底线"
            missing.append(salary_note)
        else:
            salary_note = "同口径下限达到底线"
    verified = [s for s in row["sources"] if dated(s, row["employer"])]
    job_ok = any(s.get("scope") == "job" for s in verified)
    firm_ok = any(s.get("scope") == "company" for s in verified)
    if not job_ok:
        missing.append("核对同主体的近期岗位原文与日期")
    if not firm_ok:
        missing.append("核对同主体的近期雇主资料与日期")
    weights = terms_weights(p["weights"])
    ratios = [len(matched) / max(1, len(needs)), int(target),
              int(region) if p["region"] else None,
              len(pref) / len(preferences) if preferences else None,
              (int(job_ok) + int(firm_ok)) / 2]
    total = sum(w for w, v in zip(weights, ratios) if v is not None)
    score = sum(w * v for w, v in zip(weights, ratios) if v is not None)
    if not total:
        missing.append("请为适用项分配权重")
    parts = [name + " " + (f"{round(w*v, 1):g}/{w}" if v is not None else "未设")
             for name, v, w in zip(["技能", "方向", "地区", "偏好", "证据"], ratios, weights)]
    relevant = [s.strip() for s in re.split("[。\n]+", p["experience"]) if s.strip()]
    relevant.sort(key=lambda s: sum(found(t, s) for t in matched), reverse=True)
    example = next((s for s in relevant if any(affirmed(t, s) for t in matched)
                    and not re.search(r"没有|不会|从未|尚未|同事|未参与|他人|计划|希望学", s)), "")
    greeting = f"您好，我想了解贵公司的{row['role']}岗位。"
    if matched:
        greeting += "我的相关技能包括" + "、".join(matched[:3]) + "。"
    if example and len(example) <= 120:
        greeting += example + "。"
    greeting += "请问目前还在招聘吗？谢谢！"
    return {"score": None if hard or not total or row["kind"] != "job" or not jd or not skills else round(100 * score / total),
            "state": "待核" if row["kind"] != "job" else "不符合" if hard else "待核" if missing else "可复核",
            "matched": matched, "unconfirmed": unknown, "hard": hard, "missing": missing,
            "notes": notes, "parts": parts, "salary": salary_note, "preferences": pref,
            "resume": example or "补充一段本人完成的相关任务、方法、交付物及结果。",
            "greeting": greeting}
