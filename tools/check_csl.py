#!/usr/bin/env python3
"""Validate the CSL styles: XML parses, macros resolve, no dead macros, <updated> is current.

Usage: python3 tools/check_csl.py [file.csl ...]   (default: every *.csl in the repo root)
"""
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

NS = "{http://purl.org/net/xbiblio/csl}"
ROOT = Path(__file__).resolve().parent.parent


def last_commit_day(path: Path) -> date | None:
    out = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", path.name],
        cwd=path.parent, capture_output=True, text=True,
    ).stdout.strip()
    return date.fromisoformat(out) if out else None


def check(path: Path) -> list[str]:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        return [f"{path.name}: not well-formed XML: {e}"]
    errors = []
    defined = [m.get("name") for m in root.iter(f"{NS}macro")]
    used = {e.get("macro") for e in root.iter() if e.get("macro")}
    for name in sorted(set(defined)):
        if defined.count(name) > 1:
            errors.append(f'{path.name}: macro "{name}" is defined more than once; keep one definition')
    for name in sorted(used - set(defined)):
        errors.append(f'{path.name}: macro "{name}" is used but never defined; add <macro name="{name}"> or fix the reference')
    for name in sorted(set(defined) - used):
        errors.append(f'{path.name}: macro "{name}" is defined but never used; delete it')
    updated = root.find(f"{NS}info/{NS}updated")
    if updated is None or not updated.text:
        errors.append(f"{path.name}: missing <info><updated>")
    else:
        stamp = date.fromisoformat(updated.text.strip()[:10])
        changed = last_commit_day(path)
        if changed and stamp < changed:
            errors.append(
                f"{path.name}: <updated>{updated.text.strip()}</updated> is older than the file's last "
                f"commit ({changed}); set <updated> to the date of your change so Zotero offers the new version"
            )
    return errors


def main(argv: list[str]) -> int:
    files = [Path(a).resolve() for a in argv] or sorted(ROOT.glob("*.csl"))
    errors = [e for f in files for e in check(f)]
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if not errors:
        print(f"ok: {len(files)} style(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
