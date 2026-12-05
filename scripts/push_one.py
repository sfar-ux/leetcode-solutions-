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
    for item in pushed:
        diff = item.get("difficulty", "Unknown")
        if diff in counts:
            counts[diff] += 1

    lines = [
        "# LeetCode Solutions",
        "",
        "A collection of my solved LeetCode problems, automatically synced daily.",
        "",
        "## Progress",
        "",
        f"- **Total Pushed:** {len(pushed)}",
        f"- **Easy:** {counts['Easy']} | **Medium:** {counts['Medium']} | **Hard:** {counts['Hard']}",
    ]
    if remaining_count > 0:
        lines.append(f"- **Queued:** {remaining_count} more solved problem(s) scheduled")

    lines.extend(
        [
            "",
            "## Solutions",
            "",
            "| # | Title | Difficulty | Topics | Language | Solution |",
            "|---:|---|---|---|---|---|",
        ]
    )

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
        diff = item.get("difficulty", "-")
        raw_tags = item.get("topicTags", [])[:3]
        topics = ", ".join((t["name"] if isinstance(t, dict) else str(t)) for t in raw_tags) or "-"
        lang = item.get("lang", "-")
        fname = solution_filename(item)
        lines.append(
            f"| {qid} | [{title}]({url}) | {diff} | {topics} | {lang} | [{fname}](solutions/{fname}) |"
        )

    lines.append("")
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
