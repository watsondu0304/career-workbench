# Career Workbench · 求职工作台

[简体中文](README.md) · **English**

Start with an old résumé, a job posting or a few notes about what you have done. Career Workbench matches the employer’s requirements to your experience and helps you write a résumé in Chinese or English. It can follow your existing layout or use the included one-page template. You can also use it to check openings, practise assessments and prepare for interviews.

Install it in Codex, Claude or Google Antigravity, or use the written guides in DeepSeek, Doubao and other chat assistants that accept text. [Download the skill ZIP](career-workbench.zip).

## Try it with one role

1. Share the job description or a screenshot and your résumé. If you are starting from scratch, list your education, work or projects, and what you personally delivered. Add your preferred template if you have one.
2. Specify the output. You can ask for one revised bullet, a one-page English PDF, a cover email or a complete résumé. The skill keeps dates, responsibilities and outcomes grounded in the material you share.
3. Rehearse with the version you plan to send. Ask for one interview question at a time, or request an answer that fits a particular time limit.

> Here are my résumé and the job posting. Tailor my experience to the role in one page of English, keep my dates and responsibilities accurate, then ask me one interview question about a bullet you rewrote.

## What you can do

| Your starting point | What the skill helps produce |
| --- | --- |
| A list of jobs or a screenshot | Verified application links, eligibility, deadlines, fit and specific open questions |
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
