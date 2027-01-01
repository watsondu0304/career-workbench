# Career Workbench · 求职工作台

[简体中文](README.md) · **English**

**v1.2.0** · [Windows assistant](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.2.0/CareerWorkbench.exe) · [Download the skill ZIP](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.2.0/career-workbench.zip) · [Release notes](RELEASE_NOTES.md) · [Checksums](SHA256SUMS.txt)

> The developer works primarily in finance, so job search, skill recognition and scoring have been tuned first for financial roles. You can use other industries too. Some roles may need manual adjustments to keywords, requirements or scoring weights.

Start with an old résumé, a job posting or a few notes about what you have done. Career Workbench matches the employer’s requirements to your experience and helps you write a résumé in Chinese or English. It can follow your existing layout or use the included one-page template. You can also use it to check openings, practise assessments and prepare for interviews.

Use the local board to screen openings, check sources and track which résumé you sent for each role. Install the skill in Codex, Claude or Google Antigravity, or use the written guides in DeepSeek, Doubao and other chat assistants that accept text.

## Start with the work you want to do

1. Open **个人资料** to add a target role, location, experience and confirmed skills. Add preferences, credentials, shifts, currency, pay unit and minimum as needed. Set a custom industry and vocabulary, or start with food service, delivery, engineering or finance. Confirm suggested terms against your own work.
2. **联网检索** finds public links from Shixiseng and Bing, the latest page on Arbeitnow and roles on a specified employer’s [Greenhouse board](https://docs.greenhouse.io/job-board.html). Look up employer candidates on Chinese or English Wikipedia, then add dated primary evidence about the correct entity. Coverage varies. Search snippets remain leads until you verify a specific opening.
3. Compare your skills with the full job description. Hard requirements, pay units and missing evidence are shown separately. Adjust the five weights for skills, target, location, preferences and evidence. The default is 45/20/15/10/10. Reassess after editing. Use the relevant experience to tailor your résumé and introduction.

![Fictional cross-industry board in Chinese](job-board-preview.png)

## Windows assistant

Run `CareerWorkbench.exe` on Windows with .NET Framework 4.8 and Python 3.8+ installed. Python 3.11–3.13 is recommended. The unsigned executable embeds the skill files and opens a local board in your default browser. Set `CW_PYTHON` to the path of python.exe to select an interpreter. Click **退出工作台** to exit.

The board and public search use the standard library. For the optional platform and preview tools, install Edge or Chrome and run `python -m pip install playwright Pillow pypdfium2` in that Python environment. Pillow handles images and pypdfium2 renders single-page PDFs. [Browser support](https://playwright.dev/python/docs/browsers)

- In **投递助手**, choose BOSS Zhipin or Liepin. Sign in yourself in the separate browser window. Screening is the default. Set the read limit to 0 to follow visible job links until no new jobs appear, the list ends or verification is requested.
- Review one to eight roles from one platform. Check each recipient, message and optional image before authorizing this round. Formal applications use the résumé currently selected on the platform and require a separate mode. Text, image and submission receipts are recorded independently. Ambiguity stops the run and keeps a duplicate guard.
- Follow the platform’s rules. The adapters depend on the current page structure, visible controls and account state. Contact, upload and submission flows have only been tested against local simulations. [Detailed Chinese guide](skills/career-workbench/references/assistant.md)

## Screen openings on your computer

Unzip the package. From the directory containing the `career-workbench` folder, run the command below with Python 3.8 or newer. Open the local address printed in the terminal. Reuse the same private data directory when you return.

```console
python career-workbench/scripts/job_board.py --data-dir career-private
```

1. Choose **离线演示** to try fictional data in a separate database. **返回筛选结果** brings you back to your own records. Enter a job, search online or use **导入批次 JSON** to import batches. Filter by search date and batch. Openings and leads have separate lists. Inspect each source and record what you verified.
2. Keep, dismiss or restore individual records. The day is marked complete once all its batches and leads are resolved. A role can appear on several dates and still have one application.
3. Associate a résumé filename with a role. After applying, confirm that individual role and record the actual submission date and version if known. Open **投递台账** to revisit or export the confirmed ledger before interview practice. The board interface is in Chinese. [Preview with fictional openings](job-board-preview.png) · [Board guide and import format](skills/career-workbench/references/job-board.md)

The Windows default is `%LOCALAPPDATA%\CareerWorkbench\Board`. To reuse a v1.1 directory, close the old app, back up your data and run `CareerWorkbench.exe --data-dir "D:\career-private"` with your own directory. An automatic SQLite backup is created on the first upgrade. **历史与备份** supports trusted legacy application JSON and incremental exports. Close the app before copying larger databases. The web import limit is 8 MiB.

## Build and verify

From the repository root run `python -B -m unittest discover -s tests`. On Windows run `.\windows\build.ps1 -Python python` in PowerShell to build the ZIP and EXE from the public inventory, then run the packaged offline check. Use `Start-Process .\CareerWorkbench.exe -ArgumentList --self-test -Wait -PassThru` to inspect the exit code. Zero means success. With the optional dependencies and Chrome installed, run `python -B tests/browser_checks.py` for isolated UI checks. Locally rebuilt executables may have a different hash due to build timestamps.

## Try it with one role

1. Share the job description or a screenshot and your résumé. If you are starting from scratch, list your education, work or projects, and what you personally delivered. Add your preferred template if you have one.
2. Specify the output. You can ask for one revised bullet, a one-page English PDF, a cover email or a complete résumé. The skill identifies the problem, your responsibility, the method, the deliverable and the verifiable outcome. Figures retain their time window, units and denominator or baseline. Chinese and English versions are checked independently for pagination, reading order and alignment. [Worked examples](skills/career-workbench/references/resumes.md)
3. Rehearse with the version you plan to send. Ask for one interview question at a time, or request an answer that fits a particular time limit.

> Here are my résumé and the job posting. Tailor my experience to the role in one page of English, keep my dates and responsibilities accurate, then ask me one interview question about a bullet you rewrote.

## What you can do

| Your starting point | What the skill helps produce |
| --- | --- |
| A list of jobs or a screenshot | Verified application links, eligibility, deadlines, fit and specific open questions |
| Openings collected on multiple dates or in multiple batches | A filterable local board, source checks, decisions and a deduplicated application ledger with submitted résumé versions |
| Previous work, a draft résumé or a job description | Role-specific bullets, a complete Chinese or English résumé, or a ready-to-copy application email |
| A practice question or chart | An answer with a checkable calculation, or the reasoning behind situational choices |
| The résumé you submitted and an interview time limit | A mock interview with follow-ups, technical practice and spoken answers in your own words |

The included US Letter layout centres your name and contact details. A photo you supply can sit at the upper right. Chinese body text uses a Song-style typeface, with Times New Roman for Latin text and numerals. Each of the five sections starts with a bold heading and a 1.44 pt dark grey rule. The preview contains fictional experience.

![One-page résumé layout with fictional experience](resume-preview.png)

## Install or use it in chat

The ZIP contains one folder, `career-workbench/`, with `SKILL.md` directly inside. For a project installation, copy the entire folder to the location for your client.

| Client | Installation and first use |
| --- | --- |
| Codex | Place the folder in `.agents/skills/` in your project, or `~/.agents/skills/` for personal use. Invoke `$career-workbench`. [Codex skills](https://learn.chatgpt.com/docs/build-skills) |
| Claude Code | Place the folder in `.claude/skills/` in your project, or `~/.claude/skills/` for personal use. Invoke `/career-workbench`. [Claude Code skills](https://code.claude.com/docs/en/skills) |
| Claude on the web | Go to **Customize → Skills → Upload a skill**, upload the ZIP and enable it. Availability depends on your account or organisation settings. [Claude upload guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude) |
| Google Antigravity | Place the folder in your project’s `.agents/skills/`. You can share this installation with Codex. Ask Antigravity to use Career Workbench for your task. [Antigravity skills](https://antigravity.google/docs/skills) |
| DeepSeek, Doubao and other text chats | Unzip the package. Paste `SKILL.md` and the relevant guide into your chat, then add your own materials. Use `references/resumes.md` for résumé work or `references/interviews.md` for interview practice. Provide `assets/resume.html` if you want the included layout and your client can produce files. |

The workflow guides are in Chinese. Ask for the output in your preferred language. File generation, browser control and local scripts depend on the client’s tools. Developers integrating a model can load the guides in their agent host. Volcengine AgentKit also offers custom skill ZIP uploads. [DeepSeek tool calls](https://api-docs.deepseek.com/guides/tool_calls/) · [Volcengine skill management](https://docs.volcengine.com/docs/agentkit/management-skills?lang=zh)

## Connections and personal files

For repeated connection failures, read `references/network.md` directly from the ZIP. It covers how to identify the failing connection and retest in the same client. The optional Python helper can check a local proxy listener or launch Claude Code with a temporary proxy setting. For a tab that opens but cannot be read or clicked, use `references/browser.md`.

Choose your own source materials and a private destination for your résumé and application records. The public skill ships a blank profile sheet and a blank résumé template. A photo is added only when you supply one and request its use. Files you provide to a cloud service are processed by that service.
