# 求职工作台 · Career Workbench

**简体中文** · [English](README.en.md)

**v1.2.0** · [下载 Windows 助手](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.2.0/CareerWorkbench.exe) · [下载技能 ZIP](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.2.0/career-workbench.zip) · [版本说明](RELEASE_NOTES.md) · [校验值](SHA256SUMS.txt)

> 开发者主要从事金融行业工作，工具在岗位检索、技能识别和匹配评分上优先适配了金融岗位。其他行业也可以使用，部分岗位的技能要求和评分依据可能需要手动调整。

求职工作台可以从一份旧简历、一张岗位截图，或者几段零散的经历开始。把你做过的事和想投的岗位交给它，它会对照招聘要求，挑出最相关的经历，沿用你的模板或使用内置单栏模板，整理成中文或英文简历。需要照片时，你再提供自己的照片。

投递前，可以在本地看板按日期和批次筛选岗位、核对来源。投递后，逐岗记下实际递交的简历版本，方便练习测评和模拟面试。可作为技能用于 Codex、Claude 和 Google Antigravity，也可将文字指南用于 DeepSeek、豆包及其他能阅读材料的 AI 聊天客户端。

Career Workbench turns your experience and a job description into a tailored résumé in Chinese or English. Screen openings on a local board, track the résumé you sent, practise assessments and rehearse interviews. [Read the English guide](README.en.md).

## 从一个目标岗位开始

1. **填写个人资料。** 输入想做的工作、地区、经历和实际掌握的技能。按岗位补充排班、证照、偏好和薪资底线。可输入自定义行业、关键词和评分权重。比如茶饮师可写备料与食安，配送员可写路线和单量，工程岗可写图纸与验收，投研岗可写行业研究与估值。先核对推荐词，再加入本人的技能。
2. **找职位、核对证据。** 「联网检索」可查实习僧公开入口、Bing 线索、Arbeitnow 最新一页或指定雇主的 [Greenhouse 职位](https://docs.greenhouse.io/job-board.html)。在单岗下查中英文维基百科候选主体，逐项补上雇主原始披露、日期和核对结果。地区与来源的覆盖会变化。职位和线索分列，缺少证据时保留待核。
3. **选择下一步。** 看板分别展示个人技能、岗位要求、薪资口径、硬门槛和匹配依据。对照完整 JD 更新后可重评、改简历、核对招呼语，或回看跨批次的投递进度。

![跨行业看板的虚构示例](job-board-preview.png)

## Windows 投递助手

双击上方的 `CareerWorkbench.exe`。需要 Windows、.NET Framework 4.8 和本机 Python 3.8+，建议使用 3.11–3.13。单个 EXE 内含技能文件，启动后用默认浏览器访问本机工作台。通过 `CW_PYTHON` 可指定 python.exe。退出时点「退出工作台」。这是未签名的公开构建，可核对 SHA-256 或从源码自行构建。

基础看板和联网检索使用 Python 标准库。要使用平台窗口，请准备 Edge 或 Chrome，并在同一 Python 环境运行 `python -m pip install playwright Pillow pypdfium2`。后两个依赖用于图片与单页 PDF 预览。[浏览器依赖说明](https://playwright.dev/python/docs/browsers)

- 在「投递助手」选择 BOSS 直聘或猎聘，打开独立窗口后本人登录，选城市和职位。默认只筛选，输入 0 可连续读取可见直链，遇到页末、无新增或验证即停止。筛选历史随读随存。
- 在看板选 1 至 8 个同平台岗位加入本轮。沟通前预览接收人、招呼语和可选简历图。正式投递另选模式，使用平台当前版本。明确授权只对本轮有效。回执分别记录文字、图片和正式投递。结果不明时停止并保留联系锁。
- 网站界面、账号状态和平台规则会影响可用性。仅在本地模拟页面验证了联系流程，真实消息、附件和申请提交尚未实测。请按平台规则使用。[匹配算法与操作手册](skills/career-workbench/references/assistant.md)

## 在本机筛选岗位

解压安装包，在能看到 `career-workbench` 文件夹的目录打开终端，运行下列命令，再打开终端显示的本机网址。需要 Python 3.8 或更新版本。每次用同一个私人数据目录，即可接着上次筛选。

```console
python career-workbench/scripts/job_board.py --data-dir career-private
```

1. 点「离线演示」体验虚构数据，点「返回筛选结果」回到本人记录。可手动录入、联网查找或导入批次 JSON。按日期、批次和状态筛选，点开来源记录看到了什么。
2. 逐条点「留意」「划掉」或「恢复」。全日所有批次和线索均已处理后，日期会标出「已筛完」。同一岗位在不同检索日有各自的出现记录，共用一份投递记录。
3. 为想投的岗位关联简历文件名。实际投出后，逐岗勾选确认，登记日期与递交版本。打开「投递台账」可查看或导出已确认记录。后续练面试时能找到当时交的那一份。[虚构岗位的看板预览](job-board-preview.png) · [看板用法与导入字段](skills/career-workbench/references/job-board.md)

Windows 默认数据目录为 `%LOCALAPPDATA%\CareerWorkbench\Board`。旧用户先关闭旧版，备份私人目录，用 `CareerWorkbench.exe --data-dir "D:\career-private"` 指定原目录，示例路径请换成自己的。首次升级 v1.1 数据库会先备份。可在「历史与备份」合并旧版投递 JSON 或导出增量。只合并本人可信备份。网页导入上限为 8 MiB，较大的台账请退出工作台后直接复制数据库文件。

## 构建与自检

在仓库根目录运行 `python -B -m unittest discover -s tests`。Windows PowerShell 中执行 `.\windows\build.ps1 -Python python`，按文件清单打包、用系统 .NET 编译器构建 EXE，并运行离线自检。可用 `Start-Process .\CareerWorkbench.exe -ArgumentList --self-test -Wait -PassThru` 查看退出码，0 表示通过。安装可选依赖并准备 Chrome 后可运行 `python -B tests/browser_checks.py`，使用本地测试页面验证交互。源码编译的 EXE 可能因构建时间产生不同散列。

## 第一次用它改简历

1. **给材料。** 发来旧简历和目标岗位的招聘说明（JD）或截图。还没写过简历时，提供教育、实习或项目经历即可，重点写清自己负责什么、交付了什么。有喜欢的简历版式，也可以一并提供。
2. **说清要什么。** 例如要一页英文 PDF，或者只改某段实习经历。技能会把 JD 和实际问题对照，区分个人分工与团队总量，写明使用的方法、交付物及有证据的结果。数字要能说清期间、单位、样本或比较基线。中英文版逐份检查页数、顺序、对齐和换行。[量化写法与双语例句](skills/career-workbench/references/resumes.md)
3. **拿成品继续练。** 选定准备投递的版本后，可以让它扮演面试官，就其中一段经历逐层追问。

> 这是我的旧简历和岗位截图。请保留真实的日期和分工，改成一页英文简历，并用你改过的那段经历问我一道面试题。

内置模板把姓名和联系方式置于整页中央，使用者的照片可放在右上角。中文正文采用宋体，英文和数字采用 Times New Roman。教育背景、工作经历、项目成果、其他技能、活动与兴趣爱好五个栏目均用粗体标题，上方各有一条 1.44 pt 深灰分隔线。下图使用虚构内容展示填好后的版式。

![单页简历排版示例](resume-preview.png)

## 它能帮你做什么

| 你手上有什么 | 你会拿到什么 |
| --- | --- |
| 一批岗位链接或招聘截图 | 能否申请、匹配依据、雇主发布的原文、投递入口，以及还需要确认的条件 |
| 多天或多批的岗位清单 | 可回看的筛选决定、逐条来源核对、按实际岗位去重的投递台账及对应简历版本 |
| 一份现有简历，或几段零散经历 | 按 JD 取舍的中英文简历或指定段落，可配套求职邮件 |
| 一张练习题图或一道职场情境题 | 数量题的答案与算式，或情境题选项之间的取舍 |
| 实际投递的简历与面试时限 | 一题一答的模拟、专业追问和可以当场说出口的定稿 |

## 安装与调用

ZIP 内只有一个顶层目录 `career-workbench/`，其中的 `SKILL.md` 是技能入口。使用项目级安装时，把这个目录整个放到下表位置。Codex 和 Antigravity 可以共用同一项目中的 `.agents/skills/`。

| 使用环境 | 安装位置或操作 | 开始使用 |
| --- | --- | --- |
| Codex | 项目中的 `.agents/skills/career-workbench/`，或个人目录 `~/.agents/skills/career-workbench/` | 在项目中输入 `$career-workbench` 并描述任务 |
| Claude Code | 项目中的 `.claude/skills/career-workbench/`，或个人目录 `~/.claude/skills/career-workbench/` | 在项目中输入 `/career-workbench` 并描述任务 |
| Claude 网页端 | 在 **Customize → Skills** 中选择 **Upload a skill**，直接上传 ZIP 并启用。此入口取决于账户或组织设置 | 在新对话中说明要使用「求职工作台」，附上 JD、简历或题目 |
| Google Antigravity | 项目中的 `.agents/skills/career-workbench/` | 在该项目里描述求职任务，或明确要求使用 `career-workbench` |

本机安装后，确认 `SKILL.md` 位于 `career-workbench/` 的第一层。若列表尚未刷新，重新打开该项目的会话。[Codex 技能说明](https://learn.chatgpt.com/docs/build-skills) · [Claude Code 技能说明](https://code.claude.com/docs/en/skills) · [Claude 网页端上传说明](https://support.claude.com/en/articles/12512180-use-skills-in-claude) · [Antigravity 技能说明](https://antigravity.google/docs/skills)

**DeepSeek、豆包等聊天窗口**也可以用文字版。先解压，将 `SKILL.md` 和本轮对应的指南一起贴给它。例如改简历就选 `references/resumes.md`，再附本人的经历和 JD；练面试就选 `references/interviews.md`。要按固定模板生成文件，再提供 `assets/resume.html`，使用具有文件输出能力的客户端。直接安装 ZIP、使用浏览器和运行本地脚本均取决于客户端。开发者若将模型接入代理框架，可由框架加载技能并调用已授权的工具。火山引擎 AgentKit 的技能管理支持上传自定义技能包。[DeepSeek 工具调用](https://api-docs.deepseek.com/guides/tool_calls/) · [火山引擎技能管理](https://docs.volcengine.com/docs/agentkit/management-skills?lang=zh)

## 连接不稳定时

模型反复重试时，安装目录中的 `references/network.md` 可直接阅读。它说明怎样区分重试计数、代理监听、账号权限和流式连接故障，并用原任务复测。可选的 Python 3 脚本可检查本地代理监听，或以单次代理设置启动 Claude Code。

网页能打开却无法操控时，按 `references/browser.md` 检查所属标签、正文读取和控件点击。只有网页搜索能力的环境也可接收手头的 JD 或截图，继续完成后续工作。

## 个人资料与照片

安装包随附空白资料卡和可打印为 PDF 的单栏简历。使用者选择自己的材料与交付目录，需要照片时指定本人的图片，照片只加入该份简历。公开仓库分发技能和空白模板。使用云端产品时，主动提供给该产品的文件会由该产品处理。
