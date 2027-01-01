"use strict";

const byId = (id) => document.getElementById(id);
const states = {open: "待筛", keep: "留意", hide: "已划掉", applied: "已投递"};
let model = {revision: 0, records: []};
let category = "job";
let selected = null;
let section = "board";
let demo = false;
let ready = false;
let pending = false;
let submitEdit;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(text, callback, className) {
  const node = el("button", text, className);
  node.type = "button";
  node.addEventListener("click", callback);
  return node;
}

function message(text, isError = false) {
  byId("message").textContent = text;
  byId("message").classList.toggle("error", isError);
}

async function request(path, payload, personal = false) {
  const options = payload === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json", "X-Career-Board": "1"},
    body: JSON.stringify(payload),
  };
  const response = await fetch(demo && !personal ? path.replace("/api/", "/api/demo/") : path, options);
  const body = await response.json();
  if (!response.ok) {
    const error = new Error(body.error || "操作未完成。");
    error.status = response.status;
    throw error;
  }
  return body;
}

function options(select, values, blank) {
  const old = select.value;
  select.replaceChildren();
  if (blank) select.add(new Option(blank, ""));
  for (const value of values) select.add(new Option(value, value));
  if (values.includes(old)) select.value = old;
}

function updateFilters() {
  const appearances = model.records.flatMap(r => r.appearances);
  const days = [...new Set(appearances.map(a => a.day))].sort().reverse();
  options(byId("day"), days, days.length ? "" : "暂无日期");
  const unfinishedDays = new Set(model.records.filter(r => ["open", "keep"].includes(status(r)))
    .flatMap(r => r.appearances.map(a => a.day)));
  for (const entry of byId("day").options) {
    if (entry.value && !unfinishedDays.has(entry.value)) entry.textContent += "（✓ 已筛完）";
  }
  updateBatches();
}

function updateBatches() {
  const batches = new Set();
  for (const r of model.records) {
    for (const a of r.appearances) if (a.day === byId("day").value) batches.add(a.batch);
  }
  options(byId("batch"), [...batches].sort(), "全部批次");
}

function setModel(data) {
  if (data.revision < model.revision) return;
  model = data;
  updateFilters();
  if (!ready) {
    restoreView(data.view);
    ready = true;
  }
  render();
}

function status(r) {
  return r.application ? "applied" : r.decision;
}

function identity(r) {
  return [r.employer, r.city, r.campaign, r.team, r.posting_id].filter(Boolean).join(" · ");
}

function toggle(node, active) {
  node.setAttribute("aria-pressed", String(active));
}

function render() {
  updateNav();
  if (section === "ledger") return renderLedger();
  if (section !== "board") return;

  const day = byId("day").value;
  const batch = byId("batch").value;
  const phase = byId("decision").value;
  const query = byId("search").value.trim().toLocaleLowerCase();
  const today = model.records.filter(r => r.appearances.some(a => a.day === day));
  const remaining = today.filter(r => ["open", "keep"].includes(status(r))).length;
  byId("day-summary").textContent = today.length
    ? day + (remaining ? " · 待处理 " + remaining : " · ✓ 已筛完") + " / 全日 " + today.length + " 条（含线索及全部批次）"
    : "导入检索批次，或载入虚构示例开始筛选。";
  const visible = today.filter(r =>
    r.appearances.some(a => a.day === day && (!batch || batch === a.batch)) &&
    (!phase || status(r) === phase) &&
    [identity(r), r.role, r.summary, r.detail.jd].join(" ").toLocaleLowerCase().includes(query));
  for (const [id, kind, label] of [["jobs", "job", "具体岗位"], ["leads", "lead", "待核线索"]]) {
    const tab = byId(id);
    tab.textContent = label + " " + visible.filter(r => r.kind === kind).length;
    toggle(tab, category === kind);
  }
  const rows = visible.filter(r => r.kind === category);
  if (!rows.some(r => r.id === selected)) selected = rows.length ? rows[0].id : null;
  const list = byId("list");
  list.replaceChildren();
  for (const r of rows) {
    const row = button("", () => { selected = r.id; render(); }, "record");
    row.setAttribute("aria-current", String(selected === r.id));
    row.append(el("strong", r.role), el("small", [r.employer, r.city, states[status(r)]].filter(Boolean).join(" · ")));
    row.append(el("small", scoreLabel(r), "score"));
    list.append(row);
  }
  if (!rows.length) list.append(el("p", "当前筛选下没有记录。", "empty"));
  const target = byId("detail");
  target.replaceChildren();
  const rec = rows.find(r => r.id === selected);
  if (rec) renderDetail(target, rec);
  else target.append(el("p", "选择岗位或线索查看来源。", "muted"));
  remember();
}

function block(parent, title) {
  const container = el("section", undefined, "block");
  container.append(el("h3", title));
  parent.append(container);
  return container;
}

function renderDetail(target, r) {
  target.append(el("h2", r.role), el("p", identity(r), "meta"));
  if (r.posting_url) {
    const original = el("a", "打开单岗原文");
    original.href = r.posting_url; original.target = "_blank"; original.rel = "noopener noreferrer";
    target.append(original);
  }
  if (r.summary) target.append(el("p", r.summary));
  target.append(el("p", r.appearances.map(a => a.day + " / " + a.batch).join(" · "), "meta"));
  const actions = el("div", undefined, "row-actions");
  if (!r.application) {
    for (const [value, text] of [["keep", "留意"], ["hide", "划掉"], ["open", "恢复"]]) {
      const action = button(text, () => edit({action: "decision", id: r.id, decision: value}));
      action.disabled = r.decision === value;
      actions.append(action);
    }
  }
  target.append(el("strong", states[status(r)]), actions);
  if (r.kind === "job") renderFit(target, r);
  const sources = block(target, "来源与核对");
  sources.append(button("补充来源", () => sourceForm(r)));
  if (!demo) sources.append(button("查询雇主资料", () => company(r)));
  for (const src of r.sources) {
    const item = el("div", undefined, "source");
    const label = el(src.url ? "a" : "strong", src.label);
    if (src.url) { label.href = src.url; label.target = "_blank"; label.rel = "noopener noreferrer"; }
    item.append(label, el("small", " · " + ({company:"雇主", job:"岗位", lead:"线索"})[src.scope] + " · " + (src.subject || "主体待核")), el("p", src.evidence));
    if (src.as_of) item.append(el("p", "来源日期 " + src.as_of, "meta"));
    if (src.finding) item.append(el("p", src.checked_on + " 核对 · " + src.finding));
    item.append(button(src.finding ? "更新核对记录" : "记录核对结果", () => checkForm(r, src)));
    sources.append(item);
  }
  renderTimeline(target, r);
  if (r.kind === "lead") {
    target.append(button("核实为岗位",()=>manualForm(r),"primary"));
    return;
  }
  const materials = block(target, "简历与投递");
  materials.append(el("p", "准备使用的版本 · " + (r.resume_version || "待指定")));
  const controls = el("div", undefined, "row-actions");
  controls.append(button("关联简历版本", () => resumeForm(r)));
  if (r.application) {
    materials.append(el("p", applicationText(r.application)));
    controls.append(button("修改实投信息", () => applicationForm(r)));
  } else {
    controls.append(button("登记已投递", () => applicationForm(r), "primary"));
  }
  materials.append(controls);
  if (r.application) materials.append(button("记录进度", () => stageForm(r)));
}

function applicationText(app) {
  return "实际投递 " + (app.applied_on || "日期待补") + " · 本人确认 " + app.confirmed_on +
    " · 实投简历 " + (app.resume_version || "版本待补");
}

function ledgerRecords() {
  return model.records.filter(r => r.application).sort((a, b) =>
    b.application.confirmed_on.localeCompare(a.application.confirmed_on) || a.id - b.id);
}

function renderLedger() {
  const records = ledgerRecords();
  renderReceipts();
  byId("export").disabled = !records.length;
  const box = byId("applications");
  box.replaceChildren();
  if (!records.length) box.append(el("p", "逐岗确认后，投递日期和实投版本会显示在这里。", "empty"));
  for (const r of records) {
    const row = el("article", undefined, "ledger-row");
    row.append(el("h3", r.role), el("p", identity(r), "meta"), el("p", applicationText(r.application)),
      button("修改实投信息", () => applicationForm(r)));
    row.append(el("p", [r.detail.stage, r.detail.receipt].filter(Boolean).join(" · ")), button("回看岗位", () => goTo(r)));
    box.append(row);
  }
}

async function exportLedger() {
  try { setModel(await request("/api/state")); }
  catch (error) { message(error.message, true); return; }
  const applications = ledgerRecords().map(r => ({
    id: r.id, employer: r.employer, role: r.role, posting_id: r.posting_id,
    city: r.city, campaign: r.campaign, team: r.team, posting_url: r.posting_url || null,
    applied_on: r.application.applied_on || null,
    confirmed_on: r.application.confirmed_on, resume_version: r.application.resume_version || null,
    detail: {receipt:r.detail.receipt || "",stage:r.detail.stage || ""},
  }));
  const url = URL.createObjectURL(new Blob([JSON.stringify({applications}, null, 2)], {type: "application/json"}));
  const link = el("a");
  link.href = url; link.download = "career-applications.json"; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function addField(caption, type, value, required = false) {
  const wrapper = el("label", caption);
  const field = el(type === "textarea" ? "textarea" : "input");
  if (type !== "textarea") field.type = type;
  field.value = value;
  field.required = required;
  wrapper.append(field);
  byId("fields").append(wrapper);
  return field;
}

function beginForm(r, title, saveText) {
  byId("dialog-title").textContent = title;
  byId("dialog-context").textContent = r.employer + " · " + r.role + (r.city ? " · " + r.city : "");
  byId("fields").replaceChildren();
  byId("dialog-error").textContent = "";
  byId("save").textContent = saveText;
  byId("editor").showModal();
  return model.revision;
}

function resumeForm(r) {
  const revision = beginForm(r, "关联准备使用的简历", "保存版本");
  const version = addField("文件名或版本标签", "text", r.resume_version);
  submitEdit = () => edit({action: "resume", id: r.id, revision, resume_version: version.value});
  version.focus();
}

function localToday() {
  const now = new Date();
  return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"), String(now.getDate()).padStart(2, "0")].join("-");
}

function checkForm(r, src) {
  const revision = beginForm(r, "核对来源", "保存核对结果");
  byId("dialog-context").textContent += " · " + src.label;
  const checked = addField("本次核对日期", "date", localToday(), true);
  const note = addField("看到了什么，哪些条件仍待核实", "textarea", src.finding, true);
  const subject = addField("核对后的适用主体", "text", src.subject || "", true);
  const scope = choice("资料类型", [["job","岗位"],["company","雇主"],["lead","线索"]], src.scope);
  submitEdit = () => edit({action: "check", id: r.id, revision, source_id: src.id, checked_on: checked.value, finding: note.value,subject:subject.value,scope:scope.value});
  note.focus();
}

function applicationForm(r) {
  const saved = r.application;
  const revision = beginForm(r, saved ? "修改实投信息" : "登记已投递", saved ? "保存实投信息" : "确认登记");
  const date = addField("实际投递日期（未知可留空）", "date", saved ? saved.applied_on : "");
  const version = addField("实际递交的简历版本（未知可留空）", "text", saved ? saved.resume_version : r.resume_version);
  const receipt = addField("回执或确认依据", "text", r.detail.receipt || "");
  const label = el("label", undefined, "check");
  const confirm = el("input");
  confirm.type = "checkbox"; confirm.required = true;
  label.append(confirm, document.createTextNode("我确认已实际投递这个岗位。"));
  byId("fields").append(label);
  submitEdit = () => edit({action: saved ? "amend" : "apply", id: r.id, revision, confirmed: confirm.checked,
    applied_on: date.value, resume_version: version.value, receipt: receipt.value});
}

async function save(path, payload, success) {
  if (pending) { message("数据正在保存，请稍候。"); return; }
  pending = true;
  byId("save").disabled = true;
  try {
    const result = await request(path, payload);
    invalidate();
    setModel(result);
    if (path === "/api/import") showBatch(payload.batches[0].day, payload.batches[0].batch, payload.batches[0].items[0].kind);
    if (byId("editor").open) byId("editor").close();
    message(success);
  } catch (error) {
    if (error.status === 409) {
      if (byId("editor").open) byId("editor").close();
      await refresh();
    }
    if (byId("editor").open) byId("dialog-error").textContent = error.message;
    else message(error.message, true);
  } finally {
    pending = false;
    byId("save").disabled = false;
  }
}

function edit(payload) {
  return save("/api/edit", {revision: model.revision, ...payload}, "已保存。");
}

async function refresh() {
  try { setModel(await request("/api/state")); message(""); }
  catch (error) { message(error.message, true); }
}

byId("editor-form").addEventListener("submit", event => { event.preventDefault(); submitEdit(); });
byId("cancel").addEventListener("click", () => byId("editor").close());
byId("day").addEventListener("change", () => { byId("batch").value = ""; updateBatches(); render(); });
byId("batch").addEventListener("change", render);
byId("decision").addEventListener("change", render);
byId("search").addEventListener("input", render);
byId("jobs").addEventListener("click", () => { category = "job"; render(); });
byId("leads").addEventListener("click", () => { category = "lead"; render(); });
byId("board-tab").addEventListener("click", () => navigate("board"));
byId("ledger-tab").addEventListener("click", () => navigate("ledger"));
byId("refresh").addEventListener("click", refresh);
byId("export").addEventListener("click", exportLedger);
byId("sample").addEventListener("click", () => changeMode());
byId("import").addEventListener("change", async event => {
  const input = event.target;
  const file = input.files[0];
  if (!file) return;
  try {
    if (file.size > 8 * 1024 * 1024) throw new Error("每次导入的文件应在 8 MiB 以内。");
    await save("/api/import", JSON.parse((await file.text()).replace(/^\uFEFF/, "")), "检索批次已导入。");
  } catch (error) { message(error.message, true); }
  finally { input.value = ""; }
});
// workbench.js binds the tools before the first refresh.
