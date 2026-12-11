# Copyright (c) 2026, iabodysa

from __future__ import annotations

import re
import subprocess
from datetime import datetime
from pathlib import Path

from ctlkit.config import ChangelogResult, ProjectConfig, discover_config

def validate_version(version: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version.strip())
    if not match:
        raise SystemExit(f"Invalid version, expected X.Y.Z: {version}")
    return tuple(int(part) for part in match.groups())


def app_title(app: str) -> str:
    return " ".join(part.capitalize() for part in re.split(r"[_\-\s]+", app) if part)


def changelog_filename(version: str) -> tuple[str, str]:
    major, minor, patch = validate_version(version)
    return f"v{major}", f"v{major}_{minor}_{patch}.md"


def render_changelog(title: str, version: str, summary: str, bullets: list[str],
                     released_at: str = "") -> str:
    cleaned_bullets = [bullet.strip() for bullet in bullets if bullet.strip()]
    headline = summary.strip()
    lines = [
        *([f"<!-- released: {released_at} -->"] if released_at else []),
        f"# {title} {version}",
        "",
        *([] if cleaned_bullets else [headline, ""]),
        *[f"- {bullet}" for bullet in cleaned_bullets],
        "",
    ]
    return "\n".join(lines)


def update_changelog_index(index_file: Path, version: str, rel_path: str) -> bool:
    index_file.parent.mkdir(parents=True, exist_ok=True)
    entry = f"- [{version}]({rel_path})"
    if index_file.exists():
        existing = index_file.read_text(encoding="utf-8")
    else:
        existing = "# Change Log\n\n## Latest\n\n"
    if entry in existing:
        return False
    lines = existing.splitlines()
    try:
        latest_idx = lines.index("## Latest")
        insert_at = latest_idx + 1
        while insert_at < len(lines) and not lines[insert_at].strip():
            insert_at += 1
        lines.insert(insert_at, entry)
        content = "\n".join(lines).rstrip() + "\n"
    except ValueError:
        content = "# Change Log\n\n## Latest\n\n" + entry + "\n\n" + existing.rstrip() + "\n"
    index_file.write_text(content, encoding="utf-8")
    return True


def find_release_feed(config: "ProjectConfig") -> Path | None:
    for path in sorted(config.package_path.rglob("changelog.py")):
        if "_RELEASES = [" in path.read_text(encoding="utf-8"):
            return path
    return None


def update_release_feed(feed_file: Path, version: str, title: str, app: str) -> bool:
    existing = feed_file.read_text(encoding="utf-8")
    if f"{title.split()[0] if title else ''} {version} " in existing or f" {version} —" in existing:
        return False
    marker = "_RELEASES = [\n"
    if marker not in existing:
        return False
    entry = (
        "    {\n"
        f'        "title": "{title}",\n'
        f'        "app_name": "{app}",\n'
        '        "link": "/app",\n'
        f'        "creation": "{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}",\n'
        "    },\n"
    )
    feed_file.write_text(existing.replace(marker, marker + entry, 1), encoding="utf-8")
    return True


VAGUE_HEADLINES: tuple[str, ...] = (
    "documentation update",
    "docs update",
    "documentation updates",
    "internal improvements",
    "internal safeguards",
    "various fixes",
    "minor fixes",
    "bug fixes",
    "maintenance release",
    "housekeeping",
    "chore",
    "misc",
)


def headline_is_checkable(summary: str) -> bool:
    cleaned = summary.strip().rstrip(".").strip().lower()
    if not cleaned:
        return False
    if cleaned in VAGUE_HEADLINES:
        return False
    return len(cleaned.split()) >= 4


PHONE_LINE_CHARS = 44
CLAUSE_JOINERS: tuple[str, ...] = (",", ";", " and ", " then ", " but ", " — ", " - ")


def entry_breaks_one_line(entry: str) -> str:
    if len(entry) > PHONE_LINE_CHARS:
        return f"{len(entry)} characters, over the {PHONE_LINE_CHARS} that fit one phone line"
    joiner = next((mark for mark in CLAUSE_JOINERS if mark in entry), "")
    if joiner:
        return f"more than one clause, joined by {joiner.strip()!r}"
    return ""


def recorded_entries(change_log_dir: Path, skip: Path) -> set[str]:
    entries: set[str] = set()
    for note in change_log_dir.glob("v*/*.md"):
        if note == skip:
            continue
        for line in note.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith(("#", "<!--")):
                entries.add(line[2:] if line.startswith("- ") else line)
    return entries


def refuse_long_or_repeated(entries: list[str], earlier: set[str]) -> str:
    problems = [f"{entry!r}: {reason}" for entry in entries if (reason := entry_breaks_one_line(entry))]
    problems += [f"{entry!r}: already shown in an earlier version" for entry in entries if entry in earlier]
    if not problems:
        return ""
    return ("REFUSED: every change note shows as one line of its own in What's New.\n"
            + "\n".join(problems))


def existing_bullets(text: str) -> list[str]:
    bullets = [line[2:] for line in text.splitlines() if line.startswith("- ") and line.strip() != "-"]
    return bullets or [line.strip() for line in text.splitlines()
                       if line.strip() and not line.startswith(("#", "<!--"))]


def fold_bullets(old_text: str, new_bullets: list[str]) -> tuple[list[str], int, int]:
    """Merge new_bullets into the bullets already recorded in old_text.

    Returns (merged, lines_in, lines_out). lines_in counts every old and new bullet
    line offered to the fold; lines_out counts what the merge kept. A fold that drops
    a recorded line that the merge drops is a bug — the caller checks that nothing old vanished.
    """
    old = existing_bullets(old_text)
    merged = list(old)
    for bullet in new_bullets:
        if bullet not in merged:
            merged.append(bullet)
    return merged, len(old) + len(new_bullets), len(merged)


def current_app_version(config: "ProjectConfig") -> str | None:
    pyproject = config.root / "pyproject.toml"
    if pyproject.exists():
        match = re.search(r'^version\s*=\s*"([0-9][0-9.]*)"', pyproject.read_text(encoding="utf-8"),
                          re.MULTILINE)
        if match:
            return match.group(1)
    init_file = config.package_path / "__init__.py"
    if init_file.exists():
        match = re.search(r'__version__\s*=\s*"([0-9][0-9.]*)"', init_file.read_text(encoding="utf-8"))
        if match:
            return match.group(1)
    return None


def version_is_tagged(root: Path, version: str) -> bool:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "-q", "--verify", f"refs/tags/v{version}"],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return False
    return result.returncode == 0


def refuse_stale_fold(config: "ProjectConfig", version: str) -> str:
    current = current_app_version(config)
    if not current:
        return ""
    try:
        cur_t = tuple(int(part) for part in current.split(".")[:3])
        ver_t = tuple(int(part) for part in version.split(".")[:3])
    except ValueError:
        return ""
    if ver_t > cur_t:
        return ""
    if ver_t == cur_t and not version_is_tagged(config.root, version):
        return ""
    return (
        f"Refusing to fold a note under {version}: the app's current version is {current}, "
        f"and {version} is already released. A note folded under an already-live version is "
        "never shown — only the newest version's note appears in What's New.\n"
        f"Use `changelog {current}` (or a version newer than it) instead."
    )


def run_changelog(
    root: Path | str | None = None,
    version: str = "",
    summary: str | None = None,
    bullets: list[str] | None = None,
    title: str | None = None,
    draft: bool = False,
) -> ChangelogResult:
    config = discover_config(root)
    series_dir, file_name = changelog_filename(version)
    cleaned_bullets = [bullet.strip() for bullet in (bullets or []) if bullet.strip()]
    if not summary and not draft:
        raise SystemExit("Changelog requires --summary unless --draft is set.")
    if summary and not draft and not headline_is_checkable(summary):
        raise SystemExit(
            f"Refusing this headline: {summary!r} names nothing the operator can check.\n"
            "Say what changed and where — 'Documentation update.' is the recorded example\n"
            "of a headline that fails; 'The upgrade runbook states the cutover is deferred'\n"
            "is one that passes."
        )
    if draft:
        summary = summary or "Write a concise operator-facing summary for this release."

    refusal = refuse_stale_fold(config, version)
    if refusal:
        raise SystemExit(refusal)

    change_log_dir = config.package_path / "change_log"
    output_file = change_log_dir / series_dir / file_name
    index_file = change_log_dir / "README.md"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    was_existing = output_file.exists()
    old_text = output_file.read_text(encoding="utf-8") if was_existing else ""
    folded_bullets, lines_in, lines_out = fold_bullets(old_text, cleaned_bullets)
    if not draft:
        offered = folded_bullets or [summary.strip()]
        refusal = refuse_long_or_repeated(offered, recorded_entries(change_log_dir, output_file))
        if refusal:
            raise SystemExit(refusal)
    lost = [bullet for bullet in existing_bullets(old_text) if bullet not in folded_bullets]
    if lost:
        raise SystemExit(
            f"REFUSED: folding {file_name} would drop {len(lost)} line(s) already recorded: "
            f"{lost}"
        )
    output_file.write_text(
        render_changelog(
            title or app_title(config.app),
            version,
            summary or "",
            folded_bullets,
            released_at="" if draft else datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
        encoding="utf-8",
    )
    index_updated = update_changelog_index(index_file, version, f"{series_dir}/{file_name}")
    feed_file = find_release_feed(config)
    feed_updated = False
    if feed_file and not draft:
        feed_title = f"{title or app_title(config.app)} {version} — {summary or ''}".rstrip(" —")
        feed_updated = update_release_feed(feed_file, version, feed_title, config.app)
    return ChangelogResult(
        config=config,
        version=version,
        file=output_file,
        index_file=index_file,
        created=not was_existing,
        index_updated=index_updated,
        lines_in=lines_in,
        lines_out=lines_out,
        feed_file=feed_file,
        feed_updated=feed_updated,
    )
