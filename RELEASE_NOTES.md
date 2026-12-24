# 求职工作台 v1.1.0 · Career Workbench

[下载技能 ZIP · Download the skill ZIP](https://github.com/watsondu0304/career-workbench/raw/refs/tags/v1.1.0/career-workbench.zip) · [中文使用说明](https://github.com/watsondu0304/career-workbench/blob/v1.1.0/README.md) · [English guide](https://github.com/watsondu0304/career-workbench/blob/v1.1.0/README.en.md)

## 中文

本版新增本地岗位筛选看板，并更新中英文简历写法。收到面试邀请时，可以从台账查到该岗位当时递交的简历版本。

- **本地筛选。** 按检索日期和批次查看具体岗位与待核线索，逐条保留来源、披露事实和核对结果。可留意、划掉、恢复，整日筛完状态覆盖全部批次。
- **投递与简历版本。** 同岗跨来源或跨日再现时沿用记录。本人逐岗确认实际提交，台账分别保存实际投递日、确认日及当时的简历版本。可导出 JSON。
- **量化简历。** 从 JD 选出真实问题与个人动作，用方法、交付物和可核实的结果说明贡献。补足数字的时间、单位、样本或基线，以同一组事实核对中英文单页版式。

解压安装包后，在包含 `career-workbench` 文件夹的目录运行下方命令，再打开终端显示的本机网址。看板需要 Python 3.8 或更新版本。台账保存在自己指定的数据目录中，首次试用可载入虚构示例。

```console
python career-workbench/scripts/job_board.py --data-dir career-private
```

## English

This release adds a local job board and updates the guidance for writing evidence-based résumés. When an interview invitation arrives, you can look up the version you sent for that role.

- Filter openings and leads by search date and batch. Check individual sources, record findings, keep or dismiss items, and restore them later. Completion covers the whole day.
- A role appearing in several batches keeps one application entry. Confirm each actual submission and capture its date and résumé version. Export the confirmed ledger as JSON.
- Tailor bullets to the role using the problem, personal responsibilities, method, deliverable and a supportable result. Keep the scope of each figure and check the Chinese and English one-page layouts separately.

Unzip the package and run the command above from the directory containing `career-workbench/`. Open the local address printed in the terminal. The board uses Python 3.8 or newer and stores its ledger in your chosen private directory. A fictional batch is included for practice.
