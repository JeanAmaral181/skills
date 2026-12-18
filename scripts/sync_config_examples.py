#!/usr/bin/env python3
"""Keeps every skill's assets/ceo-config.example.md in sync with the single source.

Source: ceo/assets/ceo-config.example.md (common header + one "## Chaves da <skill>" section per skill).
Each skill ships the common header plus only its own section, so it still works installed alone.
Usage: python3 scripts/sync_config_examples.py [--check]   (--check exits 1 when a copy is stale)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "ceo" / "assets" / "ceo-config.example.md"
SECTION = re.compile(r"^## Chaves da (ceo-[a-z-]+)\s*$", re.M)


def split(text):
    """Common header and {skill: section text} from the source file."""
    matches = list(SECTION.finditer(text))
    header = text[: matches[0].start()] if matches else text
    sections = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[match.group(1)] = text[match.start():end]
    return header.rstrip() + "\n", sections


def expected_copies():
    header, sections = split(SOURCE.read_text(encoding="utf-8"))
    copies = {}
    for copy in sorted(ROOT.glob("ceo-*/assets/ceo-config.example.md")):
        skill = copy.parent.parent.name
        own = sections.get(skill)
        copies[copy] = header + ("\n" + own.rstrip() + "\n" if own else "")
    return copies


def main(argv):
    stale = [path for path, text in expected_copies().items() if path.read_text(encoding="utf-8") != text]
    if "--check" in argv:
        for path in stale:
            print(f"stale: {path.relative_to(ROOT)} (run python3 scripts/sync_config_examples.py)")
        return 1 if stale else 0
    for path, text in expected_copies().items():
        path.write_text(text, encoding="utf-8")
    print(f"{len(expected_copies())} copies written from {SOURCE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
