"""Push one queued LeetCode solution to GitHub and regenerate README.md."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / ".queue"
MANIFEST_PATH = QUEUE_DIR / "manifest.json"
PUSHED_PATH = QUEUE_DIR / "pushed.json"
SOLUTIONS_DIR = ROOT / "solutions"
README_PATH = ROOT / "README.md"

LANG_EXTENSIONS = {
    "python": "py",
    "python3": "py",
    "cpp": "cpp",
    "c++": "cpp",
    "c": "c",
    "java": "java",
    "javascript": "js",
    "typescript": "ts",
    "csharp": "cs",
    "c#": "cs",
    "golang": "go",
    "go": "go",
    "rust": "rs",
    "kotlin": "kt",
    "swift": "swift",
    "ruby": "rb",
    "scala": "scala",
    "php": "php",
    "dart": "dart",
    "mysql": "sql",
    "mssql": "sql",
    "oraclesql": "sql",
    "postgresql": "sql",
    "bash": "sh",
}


def load_json(path: Path, default: list) -> list:
    if not path.exists():
        return list(default)
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ext_for_lang(lang: str) -> str:
    return LANG_EXTENSIONS.get(lang.lower().strip(), "txt")


def solution_filename(item: dict) -> str:
    qid = str(item.get("questionFrontendId") or item.get("id") or "0").zfill(4)
    slug = item["titleSlug"]
    ext = ext_for_lang(item.get("lang", "txt"))
    return f"{qid}-{slug}.{ext}"


def render_readme(pushed: list[dict], remaining_count: int) -> str:
    counts = {"Easy": 0, "Medium": 0, "Hard": 0}
    lang_counts: dict[str, int] = {}
    topic_counts: dict[str, int] = {}

    for item in pushed:
        diff = item.get("difficulty", "Unknown")
        if diff in counts:
            counts[diff] += 1
        lang = item.get("lang", "unknown")
        lang_counts[lang] = lang_counts.get(lang, 0) + 1
        for t in item.get("topicTags", []):
            name = t["name"] if isinstance(t, dict) else str(t)
            topic_counts[name] = topic_counts.get(name, 0) + 1

    total_pushed = len(pushed)
    total_all = total_pushed + remaining_count
    diff_badges = {
        "Easy": "🟢 Easy",
        "Medium": "🟡 Medium",
        "Hard": "🔴 Hard",
    }

    top_langs = ", ".join(
        f"`{k}` ({v})" for k, v in sorted(lang_counts.items(), key=lambda kv: -kv[1])
    ) or "`-`"
    top_topics = ", ".join(
        f"`{k}` ({v})"
        for k, v in sorted(topic_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    ) or "`-`"

    lines = [
        "<div align=\"center\">",
        "",
        "# 🚀 LeetCode Solutions & Interview Prep",
        "",
        "**Clean, well-structured LeetCode solutions in Python, C++, and more — synced daily at 10:00 PM.**",
        "",
        f"![Solved](https://img.shields.io/badge/LeetCode%20Pushed-{total_pushed}-FFA116?style=for-the-badge&logo=leetcode&logoColor=white)",
        f"![Easy](https://img.shields.io/badge/Easy-{counts['Easy']}-00B8A3?style=for-the-badge)",
        f"![Medium](https://img.shields.io/badge/Medium-{counts['Medium']}-FFC01E?style=for-the-badge)",
        f"![Hard](https://img.shields.io/badge/Hard-{counts['Hard']}-FF375F?style=for-the-badge)",
        "![Daily Sync](https://img.shields.io/badge/Daily%20Sync-10%3A00%20PM-blue?style=for-the-badge&logo=github)",
        "",
        "[Solutions Table](#-solutions) • [Progress](#-progress-dashboard) • [Topics](#-top-topics) • [Repo Structure](#-repository-structure)",
        "",
        "</div>",
        "",
        "---",
        "",
        "## 📊 Progress Dashboard",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| **Problems Pushed** | **{total_pushed}** / {total_all} |",
        f"| **Difficulty Breakdown** | 🟢 Easy: **{counts['Easy']}** &nbsp;•&nbsp; 🟡 Medium: **{counts['Medium']}** &nbsp;•&nbsp; 🔴 Hard: **{counts['Hard']}** |",
        f"| **Languages** | {top_langs} |",
        f"| **Queue Remaining** | {remaining_count} solved problem(s) scheduled (1/day) |",
        "",
        "## 🏷️ Top Topics",
        "",
        top_topics,
        "",
        "## 🧩 Solutions",
        "",
        "| # | Problem | Difficulty | Topics | Language | Solution |",
        "|---:|---|---|---|---|---|",
    ]

    sorted_items = sorted(
        pushed,
        key=lambda x: (
            int(x["questionFrontendId"])
            if str(x.get("questionFrontendId", "")).isdigit()
            else 999999,
            x.get("titleSlug", ""),
        ),
    )

    for item in sorted_items:
        qid = item.get("questionFrontendId") or "-"
        title = item.get("title", item["titleSlug"])
        slug = item["titleSlug"]
        url = f"https://leetcode.com/problems/{slug}/"
        diff = diff_badges.get(item.get("difficulty", ""), item.get("difficulty", "-"))
        raw_tags = item.get("topicTags", [])[:3]
        topics = ", ".join(
            f"`{t['name'] if isinstance(t, dict) else str(t)}`" for t in raw_tags
        ) or "-"
        lang = item.get("lang", "-")
        fname = solution_filename(item)
        lines.append(
            f"| {qid} | [{title}]({url}) | {diff} | {topics} | `{lang}` | [{fname}](solutions/{fname}) |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 📁 Repository Structure",
            "",
            "```text",
            "leetcode-solutions-/",
            "├── solutions/          # Accepted LeetCode solutions (e.g. 0001-two-sum.py)",
            "├── scripts/            # Daily sync & README generator",
            "└── README.md           # Auto-updated solutions index",
            "```",
            "",
            "## ⭐ Support",
            "",
            "If you find these LeetCode solutions helpful for coding interviews or DSA practice, consider giving this repository a **star**!",
            "",
        ]
    )
    return "\n".join(lines)


def run_git(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Do not commit or push")
    parser.add_argument("--init-readme", action="store_true", help="Only regenerate README.md")
    args = parser.parse_args()

    pushed = load_json(PUSHED_PATH, [])
    manifest = load_json(MANIFEST_PATH, [])

    if args.init_readme:
        README_PATH.write_text(render_readme(pushed, len(manifest)), encoding="utf-8")
        print(f"Updated README.md ({len(pushed)} solutions, {len(manifest)} queued).")
        return 0

    if not manifest:
        print("Queue is empty. No new solution to push.")
        return 0

    item = manifest.pop(0)
    SOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
    fname = solution_filename(item)
    sol_path = SOLUTIONS_DIR / fname
    sol_path.write_text(item["code"].rstrip() + "\n", encoding="utf-8")

    pushed.append(item)
    save_json(PUSHED_PATH, pushed)
    save_json(MANIFEST_PATH, manifest)

    README_PATH.write_text(render_readme(pushed, len(manifest)), encoding="utf-8")

    qid = item.get("questionFrontendId") or "?"
    title = item.get("title", item["titleSlug"])
    diff = item.get("difficulty", "")
    commit_msg = f"Solve #{qid} {title}" + (f" ({diff})" if diff else "")

    if args.dry_run:
        print(f"[DRY RUN] Would commit and push: {commit_msg} -> solutions/{fname}")
        return 0

    run_git(["add", "solutions", "README.md", ".gitignore"])
    run_git(["commit", "-m", commit_msg])
    run_git(["push", "origin", "main"])
    print(f"Pushed: {commit_msg} -> solutions/{fname} ({len(manifest)} remaining in queue)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
