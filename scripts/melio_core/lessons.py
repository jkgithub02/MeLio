from __future__ import annotations

import json
from pathlib import Path

from .clock import today_str

MAX_ACTIVE_LESSONS = 30


def load_lessons(melio_dir: Path) -> list[dict]:
    """Load active lessons from .melio/lessons.json."""
    path = melio_dir / "lessons.json"
    if not path.is_file():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def render_lessons_md(lessons: list[dict]) -> str:
    """Render .melio/LESSONS.md from active lessons."""
    lines = ["# MeLio Lessons", ""]
    if not lessons:
        lines.append("*No lessons promoted yet.*")
        return "\n".join(lines) + "\n"
    for item in lessons:
        src = f" *(from `{item['source']}`)*" if item.get("source") else ""
        lines.append(f"- `[{item['date']}]` {item['text']}{src}")
    return "\n".join(lines) + "\n"


def add_lesson(melio_dir: Path, text: str, source: str = "") -> dict:
    """Add a deduplicated lesson, archiving oldest entries past MAX_ACTIVE_LESSONS."""
    clean = text.strip()
    if not clean:
        raise ValueError("Lesson text cannot be empty.")
    lessons = load_lessons(melio_dir)
    for existing in lessons:
        if existing["text"].strip().lower() == clean.lower():
            return existing
    entry = {"date": today_str(), "text": clean, "source": source.strip()}
    lessons.append(entry)
    if len(lessons) > MAX_ACTIVE_LESSONS:
        overflow = lessons[:-MAX_ACTIVE_LESSONS]
        lessons = lessons[-MAX_ACTIVE_LESSONS:]
        arch_path = melio_dir / "lessons_archive.json"
        archived = json.loads(arch_path.read_text(encoding="utf-8")) if arch_path.is_file() else []
        archived.extend(overflow)
        arch_path.write_text(json.dumps(archived, indent=2) + "\n", encoding="utf-8")
    (melio_dir / "lessons.json").write_text(json.dumps(lessons, indent=2) + "\n", encoding="utf-8")
    (melio_dir / "LESSONS.md").write_text(render_lessons_md(lessons), encoding="utf-8")
    return entry
