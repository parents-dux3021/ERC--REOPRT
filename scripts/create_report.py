#!/usr/bin/env python3
"""Clone index.html into reports/<student>_<date>.html with student data only."""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

DOMAIN_MAX = {"A": 15, "B": 5, "C": 10, "D": 10}
STAR_GROUPS = (
    "fluency",
    "phonicsApp",
    "spellingAcc",
    "focus",
    "participation",
    "homework",
)


def parse_args() -> argparse.Namespace:
    epilog = (
        "JSON schema example:\n"
        "{\n"
        '  "course": "sp3",\n'
        '  "student": "초2 이원빈",\n'
        '  "date": "2026. 06. 19",\n'
        '  "scores": {"A": 14, "B": 5, "C": 10, "D": 10},\n'
        '  "stars": {"fluency": 5, "phonicsApp": 5, "spellingAcc": 5, "focus": 5, "participation": 5, "homework": 5},\n'
        '  "feedback": {"analysis": "...", "comment": "..."}\n'
        "}\n"
    )
    parser = argparse.ArgumentParser(
        description="Generate a student ERC achievement report HTML from index.html without altering layout.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="Path to UTF-8 JSON file with student report data.")
    source.add_argument("--json", type=str, help="Inline JSON string with student report data.")
    parser.add_argument("--template", type=Path, default=None, help="Path to index.html (defaults to workspace root).")
    parser.add_argument("--output", type=Path, default=None, help="Output HTML path (defaults to reports/이름_YYYYMMDD.html).")
    parser.add_argument("--open", action="store_true", help="Open the generated report in Google Chrome.")
    return parser.parse_args()


def load_payload(args: argparse.Namespace) -> dict:
    if args.input is not None:
        return json.loads(args.input.read_text(encoding="utf-8"))
    return json.loads(args.json)


def default_output_path(root: Path, student: str, date_str: str) -> Path:
    parts = student.strip().split()
    name_only = parts[-1] if parts else "학생"
    safe_name = re.sub(r'[\\/:*?"<>|]', "", name_only) or "학생"
    digits = re.sub(r"\D", "", date_str)
    date_part = digits[:8] if len(digits) >= 8 else (digits or "report")
    return root / "reports" / f"{safe_name}_{date_part}.html"


def strip_bold_tags(text: str) -> str:
    return re.sub(r"</?strong>", "", text, flags=re.IGNORECASE)


def update_course_select(content: str, course: str) -> str:
    content = re.sub(
        r'(<option value="sp2")(?:\s+selected)?(>)',
        rf"\1{' selected' if course == 'sp2' else ''}\2",
        content,
        count=1,
    )
    content = re.sub(
        r'(<option value="sp3")(?:\s+selected)?(>)',
        rf"\1{' selected' if course == 'sp3' else ''}\2",
        content,
        count=1,
    )
    return content


def update_input_value(content: str, element_id: str, new_value: str) -> str:
    escaped = html.escape(str(new_value), quote=True)
    pattern = rf'(<input\b[^>]*\bid="{re.escape(element_id)}"[^>]*\bvalue=")[^"]*(")'
    updated, count = re.subn(pattern, rf"\g<1>{escaped}\2", content, count=1)
    if count != 1:
        raise ValueError(f"Could not locate input#{element_id} in template.")
    return updated


def update_preset_default_scores(content: str, course: str, scores: dict[str, int]) -> str:
    course_marker = f"{course}: {{"
    start = content.find(course_marker)
    if start == -1:
        raise ValueError(f"Could not find preset block for course '{course}'.")
    other_course = "sp3" if course == "sp2" else "sp2"
    end = content.find(f"{other_course}: {{", start) if course == "sp2" else len(content)
    block = content[start:end]

    for key, val in scores.items():
        pattern = rf"({key}:\s*\{{[^}}]*?\bdefaultScore:\s*)\d+"
        block, count = re.subn(pattern, rf"\g<1>{val}", block, count=1)
        if count != 1:
            raise ValueError(f"Could not update defaultScore for {course}.{key}.")

    return content[:start] + block + content[end:]


def inject_dom_loaded_overrides(content: str, stars: dict[str, int], feedback: dict) -> str:
    lines = ["handleCourseChange();"]

    for group in STAR_GROUPS:
        if group in stars:
            lines.append(f"      setStars({json.dumps(group)}, {int(stars[group])});")

    if feedback.get("analysis"):
        clean_analysis = strip_bold_tags(str(feedback["analysis"]))
        lines.append(
            f"      document.getElementById('feedback-analysis').textContent = {json.dumps(clean_analysis, ensure_ascii=False)};"
        )
    if feedback.get("nextTitle"):
        lines.append(
            f"      document.getElementById('feedback-next-title').textContent = {json.dumps(strip_bold_tags(str(feedback['nextTitle'])), ensure_ascii=False)};"
        )
    if feedback.get("nextIntro"):
        lines.append(
            f"      document.getElementById('feedback-next-intro').textContent = {json.dumps(strip_bold_tags(str(feedback['nextIntro'])), ensure_ascii=False)};"
        )
    if feedback.get("nextList") and isinstance(feedback["nextList"], list):
        items_js = json.dumps([strip_bold_tags(str(item)) for item in feedback["nextList"]], ensure_ascii=False)
        lines.append(
            f"      document.getElementById('feedback-next-list').innerHTML = {items_js}.map(item => `<li>${{item}}</li>`).join('');"
        )
    if feedback.get("comment"):
        clean_comment = strip_bold_tags(str(feedback["comment"]))
        lines.append(
            f"      document.getElementById('feedback-comment').textContent = {json.dumps(clean_comment, ensure_ascii=False)};"
        )

    replacement = "window.addEventListener('DOMContentLoaded', () => {\n      " + "\n      ".join(lines) + "\n    });"
    target = "window.addEventListener('DOMContentLoaded', () => handleCourseChange());"
    if target not in content:
        raise ValueError("Could not locate DOMContentLoaded hook in template.")
    return content.replace(target, replacement, 1)


def validate_payload(data: dict) -> tuple[str, str, str, dict[str, int], dict[str, int], dict]:
    course = data.get("course", "sp3")
    if course not in ("sp2", "sp3"):
        raise ValueError("course must be 'sp2' or 'sp3'.")

    student = str(data.get("student", "")).strip()
    date_str = str(data.get("date", "")).strip()
    if not student or not date_str:
        raise ValueError("'student' and 'date' are required.")

    raw_scores = data.get("scores", {})
    scores: dict[str, int] = {}
    for key, max_val in DOMAIN_MAX.items():
        if key not in raw_scores:
            raise ValueError(f"Missing score for domain '{key}'.")
        val = int(raw_scores[key])
        if not (0 <= val <= max_val):
            raise ValueError(f"Score for domain '{key}' must be between 0 and {max_val}, got {val}.")
        scores[key] = val

    raw_stars = data.get("stars", {})
    stars: dict[str, int] = {}
    for group in STAR_GROUPS:
        if group in raw_stars:
            rating = int(raw_stars[group])
            if not (1 <= rating <= 5):
                raise ValueError(f"Star rating for '{group}' must be between 1 and 5.")
            stars[group] = rating

    feedback = data.get("feedback", {}) or {}
    return course, student, date_str, scores, stars, feedback


def open_in_chrome(output_path: Path) -> None:
    try:
        subprocess.Popen(["chrome.exe", str(output_path)])
    except FileNotFoundError:
        subprocess.Popen(["cmd", "/c", "start", "", "chrome", str(output_path)])


def main() -> int:
    args = parse_args()
    workspace_root = Path(__file__).resolve().parents[4]
    template_path = args.template or (workspace_root / "index.html")
    if not template_path.exists():
        print(f"Template not found: {template_path}", file=sys.stderr)
        return 1

    data = load_payload(args)
    course, student, date_str, scores, stars, feedback = validate_payload(data)

    content = template_path.read_text(encoding="utf-8")
    content = update_course_select(content, course)
    content = update_input_value(content, "ctrl-student", student)
    content = update_input_value(content, "ctrl-date", date_str)
    for key, val in scores.items():
        content = update_input_value(content, f"ctrl-score{key}", str(val))
    content = update_preset_default_scores(content, course, scores)
    content = inject_dom_loaded_overrides(content, stars, feedback)

    output_path = args.output or default_output_path(workspace_root, student, date_str)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(f"Generated: {output_path}")

    if args.open:
        open_in_chrome(output_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
