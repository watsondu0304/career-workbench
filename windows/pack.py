"""Rebuild only the public skill, from an explicit inventory."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "career-workbench"
FILES = """
SKILL.md agents/openai.yaml assets/candidate-brief.md assets/resume.html
assets/job-board/board.css assets/job-board/board.js assets/job-board/index.html
assets/job-board/example.json assets/job-board/industries.json assets/job-board/workbench.js
references/assessments.md references/browser.md references/interviews.md
references/job-board.md references/network.md references/opportunities.md
references/resumes.md references/assistant.md
scripts/board_store.py scripts/job_board.py scripts/network_preflight.py
scripts/career_fit.py scripts/public_search.py scripts/assistant_round.py scripts/platform_pages.py
""".split()


def package():
    pairs = []
    for f in sorted(FILES):
        path = SKILL / f
        if SKILL not in path.resolve().parents or path.is_symlink():
            raise ValueError("Unexpected path")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        data.decode("utf-8")
        pairs.append(("career-workbench/" + f, data))
    with ZipFile(ROOT / "career-workbench.zip", "w") as bundle:
        for name, data in pairs:
            entry = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, data, compress_type=ZIP_DEFLATED)
    print("Packaged", len(pairs), "files")


if __name__ == "__main__":
    package()
