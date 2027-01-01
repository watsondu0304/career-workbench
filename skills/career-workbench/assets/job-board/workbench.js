"use strict";
const queue = new Set();
let timer, lastView = "", planToken = "", previewId = "", activeJob = null, busy = false;
const val = id => byId(id).value.trim();
const on = (id, handler) => byId(id).addEventListener("click", async () => {
  try { await handler(); } catch (e) { message(e.message, true); }
});
const call = (name, data = {}) => request("/api/assistant/" + name, data);
const scoreLabel = r => r.kind === "lead" ? "线索 · 待核" :
  [r.fit.state, r.fit.score === null ? "" : "匹配 " + r.fit.score + " / 100"].filter(Boolean).join("  ·  ");

function restoreView(view) {
  if (view.day && [...byId("day").options].some(o => o.value === view.day)) {
    byId("day").value = view.day;
    updateBatches();
    if ([...byId("batch").options].some(o => o.value === view.batch)) byId("batch").value = view.batch;
  }
  category = view.category === "lead" ? "lead" : "job";
  byId("decision").value = view.phase || "";
  selected = view.selected || null;
}

function remember() {
  if (!ready) return;
  const v = {day:val("day"), batch:val("batch"), phase:val("decision"), selected, category};
  if (JSON.stringify(v) === lastView) return;
  lastView = JSON.stringify(v);
  request("/api/view", v).catch(e => message(e.message, true));
}

function navigate(name) {
  section = name;
  message("");
  for (const id of ["query", "platform-query"]) {
    if (!val(id)) byId(id).value = model.profile.target || "";
  }
  if (!val("place")) byId("place").value = model.profile.region || "";
  render();
}

function updateNav() {
  for (const name of ["board","desk","find","ledger","backup"]) {
    toggle(byId(name+"-tab"), section === name);
    byId(name).hidden = section !== name;
  }
  byId("onboard").hidden = section !== "board" || !!model.profile.target || demo;
  if (section === "backup") {
    const rounds = byId("rounds");
    rounds.replaceChildren(el("p", "当前台账版本 " + model.revision, "meta"));
    const all = model.records.flatMap(r => r.appearances).sort((a,b)=>b.day.localeCompare(a.day));
    const seen = new Set();
    for (const a of all) {
      const label = a.day + " / " + a.batch;
      if (!seen.has(label)) rounds.append(button(label, () => showBatch(a.day, a.batch)));
      seen.add(label);
    }
  }
  if (section === "desk") renderQueue();
}

function showBatch(day, batch, kind = "job", id = null) {
  restoreView({day, batch, category: kind, selected:id});
  byId("search").value = "";
  navigate("board");
}

function goTo(r) {
  const a = r.appearances[0];
  showBatch(a.day, a.batch, r.kind, r.id);
}

let savedSearch = "";
async function changeMode() {
  if (pending || busy) return message("请先完成或停止本轮操作。", true);
  pending = true;
  try {
    if (!demo) {
      await call("clear");
      savedSearch = val("search");
    }
    const next = demo ? await request("/api/state", undefined, true) :
      await request("/api/demo/demo-load", {});
    queue.clear();
    resetDesk();
    demo = !demo;
    byId("sample").textContent = demo ? "返回筛选结果" : "离线演示";
    byId("demo-hint").hidden = !demo;
    for (const id of ["find-tab","desk-tab"]) byId(id).disabled = demo;
    byId("restore").parentElement.hidden = demo;
    byId("import").parentElement.hidden = demo;
    byId("search").value = demo ? "" : savedSearch;
    for (const id of ["query","place","platform-query","org"]) byId(id).value = "";
    for (const id of ["hits","evidence"]) byId(id).replaceChildren();
    activeJob = null;
    lastView = "";
    model = {revision:-1,records:[]};
    section = "board";
    ready = false;
    byId("day").replaceChildren();
    byId("batch").replaceChildren();
    setModel(next);
    message("");
  } catch(e) { message(e.message, true); }
  finally { pending = false; }
}

function choice(label, items, value) {
  const wrapper = el("label", label);
  const input = el("select");
  for (const [key, name] of items) input.add(new Option(name, key));
  if (items.some(([k]) => k === value)) input.value = value;
  wrapper.append(input);
  byId("fields").append(wrapper);
  return input;
}

function profileForm() {
  const p = model.profile;
  const rev = beginForm({employer:"保存在本机",role:"随时可改"}, "我的求职方向", "保存并重新评分");
  const form = {};
  const field = (k,label,kind="text") => form[k]=addField(label,kind,p[k] || "");
  field("industry","行业 · 可直接输入任意行业").setAttribute("list","sectors");
  const list = el("datalist");
  list.id = "sectors";
  for (const item of ["餐饮茶饮","配送物流","工程建设","金融投研"]) list.append(new Option(item,item));
  byId("fields").append(list);
  field("target","目标职位（多个词用逗号分开）");
  field("region","意向地区");
  field("experience","我实际做过的工作、交付物及成果（逐行填写，可能用于招呼语）","textarea");
  field("keywords","补充行业关键词 · 用于分析岗位");
  field("skills","本人确认的技能（逗号分开）");
  const suggestions = el("div",undefined,"row-actions");
  byId("fields").append(button("从经历提取待确认技能",async () => {
    try {
      const data = await request("/api/suggest", values(form));
      suggestions.replaceChildren(el("span",data.terms.length ? "点选本人确实掌握的技能" : "可直接手填技能，或补充行业关键词。"));
      for (const t of data.terms) suggestions.append(button(t, () => {
        const s = new Set(form.skills.value.split(/[,，、]/).map(x=>x.trim()).filter(Boolean));
        s.add(t);
        form.skills.value = [...s].join("，");
      }));
    } catch(e) { byId("dialog-error").textContent=e.message; }
  }), suggestions);
  field("licenses","持有证照与已核实资格");
  field("shifts","能接受的排班");
  field("preferences","偏好关键词");
  field("avoid","明确排除的岗位词");
  field("minimum","薪资底线金额（可留空）");
  form.currency=choice("币种",[["CNY","人民币"],["USD","美元"],["EUR","欧元"]],p.currency);
  form.unit=choice("计薪口径",["月","时","日","单","年"].map(u=>[u,"每"+u]),p.unit);
  field("weights","评分权重 · 技能、方向、地区、偏好、证据").placeholder = "45,20,15,10,10";
  submitEdit = async () => {
    await edit({revision:rev, action:"profile",profile:values(form)});
    if (!byId("editor").open) {
      for (const id of ["query","platform-query"]) byId(id).value=model.profile.target || "";
      byId("place").value=model.profile.region || "";
      queue.clear();
      renderQueue();
    }
  };
}

function values(inputs) {
  return Object.fromEntries(Object.entries(inputs).map(([k,n])=>[k,n.value.trim()]));
}

function manualForm(lead) {
  const src=lead?.sources[0];
  beginForm(lead || {employer:"手动录入",role:"以原文为准"},"录入具体岗位","保存到看板");
  const fields={};
  for (const [name,label,initial] of [["employer","招聘主体"],["role","职位名称"],["city","城市"],
    ["posting_id","职位编号",lead?.posting_id],["posting_url","单岗原文",src?.url],["campaign","招聘批次"],
    ["jd","完整 JD"],["salary","原始薪资与计薪单位"],["recruiter","招聘人"],["as_of","原文日期"]]) {
    fields[name]=addField(label,name==="jd"?"textarea":name==="as_of"?"date":name==="posting_url"?"url":"text",initial||"",["employer","role","jd"].includes(name));
  }
  submitEdit=()=>{
    const row=values(fields);
    row.kind="job";
    row.sources=[{scope:"job",label:src?.label || "本人核对的原文",url:row.posting_url,as_of:row.as_of,subject:row.employer,evidence:row.jd.slice(0,450)}];
    return save("/api/import",{batches:[{day:localToday(),batch:"本人核实",items:[row]}]},"已保存具体岗位，原线索保留在历史中。");
  };
}
on("manual",()=>manualForm(null));

function detailForm(r) {
  const revision = beginForm(r, "核对岗位与硬门槛", "保存并重评");
  const fields = {};
  for (const [name,label] of [["jd","完整 JD"],["salary","原始薪资（含币种与单位）"],["shift","排班"],["requirements","必备技能和证照（逗号分开）"],["recruiter","原文招聘人"]]) {
    const detail = r.detail;
    if (detail["pending_"+name]) byId("fields").append(el("p","新来源待核 · "+detail["pending_"+name],"review-note"));
    fields[name] = addField(label,name==="jd"?"textarea":"text",detail[name]||"");
  }
  fields.eligibility = choice("本人已核对全部硬门槛", ["待核","符合","不符合"].map(k=>[k,k]), "待核");
  submitEdit = () => edit({action:"detail",revision,id:r.id,...values(fields)});
}

function stageForm(r) {
  const revision = beginForm(r,"更新申请进度","记录");
  const stage = addField("当前状态或面试进度","text",r.detail.stage||"",true);
  submitEdit = () => edit({action:"stage",revision,id:r.id,stage:stage.value});
}

function sourceForm(r, src={}) {
  const revision = beginForm(r,"添加来源与适用主体","保存来源");
  const fields = {scope:choice("资料类型",[["job","岗位"],["company","雇主"],["lead","线索"]],src.scope)};
  for (const [name,label,type] of [["subject","来源实际对应的主体","text"],["label","来源名称","text"],["url","原始链接","url"],["as_of","来源日期（未知留空）","date"],["evidence","原文事实","textarea"]]) {
    fields[name] = addField(label,type,src[name] || "",["label","evidence"].includes(name));
  }
  submitEdit = () => edit({action:"source",revision,id:r.id,...values(fields)});
}

function renderFit(target, r) {
  const d = r.detail, f=r.fit;
  const section = block(target, scoreLabel(r));
  section.append(el("p",f.parts.join("  ·  "),"meta"));
  for (const [label,items] of [["门槛",f.hard],["已确认技能",f.matched],["岗位提及，待确认",f.unconfirmed],["偏好",f.preferences],["需要核实",f.missing]]) {
    if (items.length) section.append(el("p",label+" · "+items.join("、"),label==="门槛"?"review-note":""));
  }
  section.append(el("p",[d.salary,d.shift,f.salary].filter(Boolean).join(" · ")));
  for (const n of f.notes) section.append(el("p",n,"meta"));
  const desc=el("details");
  desc.append(el("summary","完整 JD 与任职要求"),el("p",d.jd||"等待补充岗位原文。","original"));
  section.append(desc);
  if (Object.keys(d).some(k=>k.startsWith("pending_") && d[k])) section.append(el("p","有新的岗位资料，打开核对窗口比较。","review-note"));
  section.append(button("核对岗位与重评",()=>detailForm(r)));
  const note = block(target, "简历重点与招呼语");
  note.append(el("p",f.resume),el("p",f.greeting,"source"));
  if (!demo && !r.application && r.decision!=="hide" && !r.delivery) {
    const actions = el("div",undefined,"row-actions");
    actions.append(button(queue.has(r.id)?"移出本轮":"加入本轮",()=>{
      if (queue.has(r.id)) queue.delete(r.id);
      else if (queue.size<8) queue.add(r.id);
      else return message("每轮最多选 8 个岗位。", true);
      invalidate();
      render();
    }),button("打开投递助手",()=>navigate("desk")));
    note.append(actions);
  }
}

function receiptText(d) {
  return d.at+" · 文字 "+d.message+" · 图片 "+d.picture+" · 正式投递 "+d.formal;
}

function renderTimeline(target,r) {
  const history = el("details");
  history.append(el("summary","状态历史 · "+r.history.length));
  for (const item of [...r.history].reverse()) history.append(el("p",[item.at,item.action,item.note].join(" · "),"meta"));
  if (r.delivery) target.append(el("p",receiptText(r.delivery),"source"));
  if (r.detail.stage || r.detail.receipt) target.append(el("p",[r.detail.stage,r.detail.receipt].filter(Boolean).join(" · ")));
  target.append(history);
}

function renderReceipts() {
  const container=byId("receipts");
  container.replaceChildren();
  for (const r of model.records.filter(r=>r.delivery)) {
    container.append(button(r.employer+" · "+r.role,()=>goTo(r)),el("p",receiptText(r.delivery)));
  }
  if (!container.childElementCount) container.append(el("p","尚无本机联系记录。","meta"));
}

function linkTo(label,url) {
  const a=el("a",label);
  if (/^https?:\/\//i.test(url)) a.href=url;
  a.target="_blank";
  a.rel="noopener noreferrer";
  return a;
}

function company(r) {
  activeJob=r;
  byId("org").value=r.employer;
  byId("evidence").replaceChildren(el("p","将资料关联到 "+r.employer+" · "+r.role));
  navigate("find");
  byId("org").focus();
}

async function lookup(org) {
  const list=byId(org?"evidence":"hits");
  const btn=byId(org?"org-search":"lookup");
  const provider=org?"company":val("provider");
  const query=org?val("org"):val("query");
  if (!query) return message("请填写检索词。",true);
  btn.disabled=true;
  list.replaceChildren(el("p","查询中…"));
  const job=activeJob;
  try {
    const data=await request("/api/search",{source:provider,query,city:org?"":val("place"),lang:val("lang"),board:provider==="greenhouse"?val("token"):""});
    if (demo || (org && job!==activeJob)) return;
    const result=org?data.sources:data.items;
    list.replaceChildren(el("p",result.length?"返回 "+result.length+" 条 · 请核对原文":"本次未找到可核实的结果。可换关键词、来源或从平台读取。","meta"));
    const chosen=new Set();
    for (const row of result) {
      const card=el("article",undefined,"source");
      if (org) {
        card.append(linkTo(row.label,row.url),el("p",row.evidence),el("small","查询日 "+row.observed+" · 适用主体 "+row.subject+" · 披露日待核"));
        if (job) card.append(button("作为候选来源添加至 "+job.role,()=>sourceForm(job,row)));
      } else {
        const checkbox=el("input");
        checkbox.type="checkbox";
        checkbox.addEventListener("change",()=>checkbox.checked?chosen.add(row):chosen.delete(row));
        const title=el("label",undefined,"inline");
        title.append(checkbox,document.createTextNode([row.role,row.employer,row.city,row.salary].filter(Boolean).join(" · ")));
        const src=row.sources[0];
        card.append(title,linkTo(src.label,src.url),el("small"," · "+(src.as_of||"日期待核")),el("p",(row.jd||row.summary||src.evidence).slice(0,200)));
      }
      list.append(card);
    }
    if (!org && result.length) list.append(button("将勾选结果加入看板",()=>{
      if (!chosen.size) return message("请选择要加入的结果。",true);
      const batch=provider+" · "+query;
      category=[...chosen][0].kind;
      save("/api/import",{batches:[{day:data.day,batch,items:[...chosen]}]},"已导入。");
    },"primary"));
  } catch(e) { list.replaceChildren(el("p",e.message,"review-note")); }
  finally { btn.disabled=false; }
}

function invalidate() {
  planToken="";
  byId("plan").hidden=true;
  byId("authorize").checked=false;
  byId("run").disabled=true;
}

function resetDesk() {
  invalidate();
  previewId="";
  byId("preview").removeAttribute("src");
  byId("preview").hidden=true;
  byId("attach").checked=false;
  byId("attach").disabled=true;
  byId("picture").value="";
  byId("mode").value="";
  byId("version").value="";
}

function renderQueue() {
  const box=byId("queue");
  box.replaceChildren();
  if (!queue.size) box.append(el("p","当前未选岗位","meta"));
  for (const id of queue) {
    const r=model.records.find(r=>r.id===id);
    if (!r) continue;
    const line=el("p");
    line.append(button("移出",()=>{queue.delete(id);invalidate();renderQueue();}),
      button(r.employer+" · "+r.role,()=>goTo(r)),document.createTextNode("  "+scoreLabel(r)));
    box.append(line);
  }
}

async function report(state) {
  clearTimeout(timer);
  busy=state.busy;
  byId("progress").textContent=state.status;
  for (const id of ["review","capture","sample","open-platform","close-platform","picture"]) byId(id).disabled=busy;
  if (busy) {
    timer=setTimeout(async()=>{
      try { await report(await call("progress")); }
      catch(e) { message(e.message,true); }
    },900);
  } else {
    await refresh();
  }
}

async function command(name,data) {
  const state=await call(name,data);
  resetDesk();
  await report(state);
}

on("open-platform",()=>command("open",{site:val("site"),query:val("platform-query"),channel:val("channel")}));
on("close-platform",()=>command("close"));
on("capture",()=>command("capture",{limit:Number(val("limit"))}));
on("stop",()=>command("stop"));
on("clear-image",()=>command("clear"));
byId("picture").addEventListener("change",async event=>{
  const file=event.target.files[0];
  if (!file) return;
  invalidate();
  byId("attach").checked=false;
  byId("attach").disabled=true;
  byId("preview").hidden=true;
  try {
    if (file.size>20*1024*1024) throw Error("文件需在 20 MiB 内。");
    const data=await new Promise((resolve,reject)=>{
      const reader=new FileReader();
      reader.onload=()=>resolve(reader.result.split(",")[1]);
      reader.onerror=()=>reject(Error("文件读取失败。"));
      reader.readAsDataURL(file);
    });
    const response=await call("preview",{data});
    if (demo || event.target.files[0]!==file) return;
    previewId=response.preview_id;
    byId("preview").src="data:image/png;base64,"+response.preview;
    byId("preview").hidden=false;
    byId("attach").disabled=false;
    message("已在本机生成预览。请核对文字和收件人。");
  } catch(e) { message(e.message,true); }
});
for (const id of ["mode","version","attach","site","channel"]) byId(id).addEventListener("input",invalidate);
on("review",async()=>{
  invalidate();
  if (!val("mode")) throw Error("当前为只筛选。若要实际联系，请选择操作方式。");
  const plan=await call("plan",{ids:[...queue],revision:model.revision,formal:val("mode")==="formal",
    picture:byId("attach").checked,preview_id:previewId,resume_version:val("version")});
  const target=byId("recipients");
  target.replaceChildren(el("h3","本轮 "+plan.items.length+" 岗 · 5 分钟内有效"));
  for (const r of plan.items) {
    const row=el("article",undefined,"source");
    row.append(linkTo([r.employer,r.role,r.recruiter].join(" · "),r.url),el("p",r.message),
      el("p",[plan.picture?"附预览图片":"仅发文字",plan.formal?"正式投递 · "+plan.version:"仅沟通"].join(" · ")));
    target.append(row);
  }
  planToken=plan.token;
  byId("plan").hidden=false;
});
on("authorize",()=>{byId("run").disabled=!byId("authorize").checked || !planToken;});
on("run",async()=>{
  if (!byId("authorize").checked || !planToken) return;
  const token=planToken;
  invalidate();
  await command("run",{token,authorize:true});
  queue.clear();
  renderQueue();
});

on("find-tab",()=>navigate("find"));
on("desk-tab",()=>navigate("desk"));
on("backup-tab",()=>navigate("backup"));
on("to-desk",()=>{byId("platform-query").value=val("query");navigate("desk");});
on("lookup",()=>lookup(false));
on("org-search",()=>lookup(true));
on("profile",profileForm);
on("start-profile",profileForm);
on("exit",async()=>{
  if (!confirm("结束本机服务并关闭助手的独立浏览器？")) return;
  clearTimeout(timer);
  await request("/api/exit",{});
  document.body.replaceChildren(el("h2","工作台已关闭，可以关闭此页。"));
});

on("save-backup",async()=>{
  const data=await request("/api/export",{since:Number(val("since"))});
  const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);
  const a=el("a");
  a.href=url;
  a.download=(demo?"demo":"career")+"-ledger-"+data.revision+".json";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1200);
});
byId("restore").addEventListener("change",async event=>{
  try {
    const f=event.target.files[0];
    if (!f || demo || !confirm("只合并本人可信备份。文件可以增加实投记录和联系保护锁，确认继续？")) return;
    if (f.size>8*1024*1024) throw Error("请按增量分批合并，每批最多 8 MiB。");
    await save("/api/restore",{trusted:true,backup:JSON.parse(await f.text())},"台账合并完成。");
  } catch(e) { message(e.message,true); } finally { event.target.value=""; }
});
refresh();
