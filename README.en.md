# Career Workbench · 求职工作台

[简体中文](README.md) · **English**

**v1.1.0** · [Download the skill ZIP](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.1.0/career-workbench.zip) · [Release notes](RELEASE_NOTES.md)

Start with an old résumé, a job posting or a few notes about what you have done. Career Workbench matches the employer’s requirements to your experience and helps you write a résumé in Chinese or English. It can follow your existing layout or use the included one-page template. You can also use it to check openings, practise assessments and prepare for interviews.

Use the local board to screen openings, check sources and track which résumé you sent for each role. Install the skill in Codex, Claude or Google Antigravity, or use the written guides in DeepSeek, Doubao and other chat assistants that accept text.

## Screen openings on your computer

Unzip the package. From the directory containing the `career-workbench` folder, run the command below with Python 3.8 or newer. Open the local address printed in the terminal. Reuse the same private data directory when you return.

```console
python career-workbench/scripts/job_board.py --data-dir career-private
```

1. In an empty workspace, choose **载入虚构示例** to try the fictional data. For your own search results, follow the example JSON format and select **导入批次 JSON**. Filter by search date and batch. Openings and leads have separate lists. Inspect each source and record what you verified.
2. Keep, dismiss or restore individual records. The day is marked complete once all its batches and leads are resolved. A role can appear on several dates and still have one application.
3. Associate a résumé filename with a role. After applying, confirm that individual role and record the actual submission date and version if known. Open **投递台账** to revisit or export the confirmed ledger before interview practice. The board interface is in Chinese. [Preview with fictional openings](job-board-preview.png) · [Board guide and import format](skills/career-workbench/references/job-board.md)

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
