# 求职工作台 v1.2.0 · Career Workbench

[Windows 助手 · EXE](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.2.0/CareerWorkbench.exe) · [技能包 · ZIP](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.2.0/career-workbench.zip) · [中文说明](https://github.com/watsondu0304/career-workbench/blob/v1.2.0/README.md) · [English guide](https://github.com/watsondu0304/career-workbench/blob/v1.2.0/README.en.md) · [SHA-256](https://github.com/watsondu0304/career-workbench/blob/v1.2.0/SHA256SUMS.txt)

## 中文

开发者主要从事金融行业工作，工具在岗位检索、技能识别和匹配评分上优先适配了金融岗位。其他行业也可以使用，部分岗位的技能要求和评分依据可能需要手动调整。

- **按本人经历匹配岗位。** 从茶饮、配送、工程、投研或自定义行业开始，核对真实技能、地区、计薪口径、排班和证照。按完整 JD 解释匹配分，缺少的证据单列。
- **联网检索与台账。** 分开记录具体职位、公开线索与雇主依据。按日期和批次回到筛选结果，保留状态历史、实投版本和回执。演示数据单独保存。
- **Windows 投递助手。** BOSS 直聘与猎聘默认只筛选。可连续读取可见职位，预览简历图或单页 PDF。联系前核对 1 至 8 个同平台岗位和逐岗招呼语，仅执行明确授权的这一轮。文字、图片和正式投递分别核对，遇验证或不确定即停止。

Windows EXE 未签名，需要 .NET Framework 4.8 和本机 Python 3.8+。平台窗口与预览另需 Edge 或 Chrome、Playwright、Pillow 和 pypdfium2。真实发信、上传及正式投递尚未实测。升级前备份旧数据，使用原目录启动。技能安装名仍为 `career-workbench`。

## English

The developer works primarily in finance. Search, skill recognition and scoring were tuned for financial roles first. Other fields may need manual adjustments to keywords, requirements or weights.

- Review your own experience and skills for food service, delivery, engineering, finance or a custom field. Compare roles with evidence, pay units, shifts and credentials.
- Search public listings and employer information. Keep leads separate, revisit batches, merge trusted backups and link receipts to the résumé you actually sent.
- The Windows assistant starts in screening mode. Review 1–8 roles on one platform and authorize only that round. Text, image and application receipts are tracked separately.

The unsigned Windows launcher requires .NET Framework 4.8 and local Python 3.8+. Platform and preview features also need Edge or Chrome, Playwright, Pillow and pypdfium2. BOSS Zhipin and Liepin delivery flows were tested on local simulations only. Back up the old data directory before reusing it. The skill name remains `career-workbench`.
