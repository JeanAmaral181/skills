#!/usr/bin/env python3
"""
dup_scan - find copy-paste duplication in a codebase, no dependencies.

AI-assisted code clones at roughly 4x the human rate (GitClear 2024); "copy /
paste" has overtaken "reuse". This scanner is the mechanical gate that frees a
reviewer's attention for architecture: it flags repeated blocks so a human (or
agent) can decide whether to extract a shared function.

It detects Type-1/Type-2 clones - exact and whitespace/comment-reformatted
copies - using normalized sliding windows with greedy extension to report the
*maximal* duplicated region rather than dozens of overlapping fragments. It does
NOT detect Type-4 semantic clones (same behavior, different code); that still
needs human judgment, which is the point.

Noise is cut by default: test files are skipped (--include-tests), and blocks
made only of imports or only of style declarations (StyleSheet.create, style
objects) are not reported (--include-boilerplate brings them back).

--changed REF is the review mode: the whole tree is still the comparison base,
but only clones with at least one side in a file changed since REF (git diff
--name-only REF, plus untracked files) are reported. Without git, it fails.

Usage:
    dup_scan .                         # scan current tree
    dup_scan . --changed origin/main   # only clones that touch my change
    dup_scan src/ --min-lines 6        # only blocks of 6+ lines
    dup_scan . --ext .py,.ts --json    # restrict languages, machine output
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

from _scan_common import (DEFAULT_CODE_EXTS, add_common_filter_args, exit_code, iter_files,
                          resolve_filters, resolve_root, run_cli)

# Duplication is worth catching in shell and SQL too, not just app languages.
DUP_EXTS = DEFAULT_CODE_EXTS + (".sh", ".sql")
_HASH_EXTS = {".py", ".rb", ".sh", ".yml", ".yaml", ".toml", ".pl", ".r", ".ex", ".exs"}
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)

# Boilerplate that repeats by nature; extracting it rarely pays.
_IMPORT_LINE = re.compile(
    r"^(import\b|from\s+\S+\s+import\b|export\s+(\*|\{).*\bfrom\b|\}\s*from\s|"
    r"(const|let|var)\s+.*=\s*require\(|alias\s|require\s|use\s|using\s|package\s)")
_IMPORT_NAME = re.compile(r"^[\w$]+(\s+as\s+[\w$]+)?,?$")  # one name of a multi-line import
_STYLE_KEY = re.compile(
    r"^(flex\w*|margin\w*|padding\w*|border\w*|backgroundColor|color|font\w*|lineHeight|"
    r"text\w*|align\w*|justify\w*|width|height|min\w*|max\w*|position|top|bottom|left|"
    r"right|zIndex|opacity|shadow\w*|elevation|overflow|gap|rowGap|columnGap|aspectRatio|"
    r"letterSpacing|transform|display|tint\w*|resizeMode|inset\w*)\s*:\s*[^{}]*,?$")
_STYLE_FRAME = re.compile(r"^(\}\)?[,;]?|[\w$]+\s*:\s*\{|.*StyleSheet\.create\(\{)$")


def _is_boilerplate(block: list[str]) -> bool:
    """True when a clone is only imports and/or style declarations (the greedy
    extension often joins a file's import list to the StyleSheet below it)."""
    anchors = (_IMPORT_LINE, _STYLE_KEY)
    fillers = (_IMPORT_NAME, _STYLE_FRAME)
    return all(any(r.match(t) for r in anchors + fillers) for t in block) \
        and any(r.match(t) for r in anchors for t in block)


def _strip_comments(text: str, ext: str) -> str:
    """Best-effort comment removal so reformatting doesn't hide a clone.

    Heuristic by design: it can over-strip a `//` or `#` inside a string
    literal, which is acceptable for a duplication signal.
    """
    if ext in _HASH_EXTS:
        return "\n".join(line.split("#", 1)[0] for line in text.splitlines())
    text = _BLOCK_COMMENT.sub("", text)  # /* ... */
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


def _significant_lines(path: Path, ext: str, min_chars: int) -> list[tuple[int, str]]:
    """Return [(original_line_no, normalized_text)] for non-trivial lines."""
    try:
        raw = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    out: list[tuple[int, str]] = []
    for lineno, original in enumerate(_strip_comments(raw, ext).splitlines(), start=1):
        norm = re.sub(r"\s+", " ", original.strip())
        if len(norm) >= min_chars:
            out.append((lineno, norm))
    return out


def _find_clones(files: list[tuple[Path, list[tuple[int, str]]]], window: int,
                 keep_boilerplate: bool = False):
    """Greedy maximal-clone detection over normalized lines.

    Seeds on identical N-line windows, then extends both copies forward while
    lines keep matching, so a 40-line paste is one finding, not 35.
    """
    # Flatten to per-file normalized-text arrays for O(1) line comparison.
    norm = [[t for _, t in lines] for _, lines in files]
    seen: dict[str, tuple[int, int]] = {}        # window hash -> first (file, idx)
    consumed: set[tuple[int, int]] = set()        # window-start positions already in a clone
    clones: list[dict[str, Any]] = []

    for fi, arr in enumerate(norm):
        limit = len(arr) - window + 1
        for i in range(max(0, limit)):
            if (fi, i) in consumed:
                continue
            key = "\n".join(arr[i:i + window])
            if key not in seen:
                seen[key] = (fi, i)
                continue
            f1, j = seen[key]
            # Extend the match forward in both copies.
            length = window
            while (j + length < len(norm[f1]) and i + length < len(arr)
                   and norm[f1][j + length] == arr[i + length]):
                length += 1
            for k in range(length):
                consumed.add((f1, j + k))
                consumed.add((fi, i + k))
            if not keep_boilerplate and _is_boilerplate(arr[i:i + length]):
                continue
            a_lines = files[f1][1]
            b_lines = files[fi][1]
            clones.append({
                "lines": length,
                "a": {"file": str(files[f1][0]),
                      "start": a_lines[j][0], "end": a_lines[j + length - 1][0]},
                "b": {"file": str(files[fi][0]),
                      "start": b_lines[i][0], "end": b_lines[i + length - 1][0]},
                "snippet": "\n".join(arr[i:i + min(length, 6)]),
            })
    clones.sort(key=lambda c: c["lines"], reverse=True)
    return clones


def changed_files(root: Path, ref: str) -> set[Path]:
    """Files changed since ref (plus untracked ones), as resolved paths; exits 1 without git."""
    cwd = root if root.is_dir() else root.parent
    out: set[Path] = set()
    for cmd in (["git", "--no-optional-locks", "diff", "--name-only", "--relative", ref, "--"],
                ["git", "--no-optional-locks", "ls-files", "--others", "--exclude-standard"]):
        res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"dup_scan: --changed needs a git repo and a valid ref: {res.stderr.strip()}",
                  file=sys.stderr)
            raise SystemExit(1)
        out.update((cwd / line).resolve() for line in res.stdout.splitlines() if line)
    return out


def scan(root: Path, exts: set[str], ignores: set[str], window: int, min_chars: int,
         include_tests: bool = False, keep_boilerplate: bool = False,
         changed: Optional[set[Path]] = None) -> dict[str, Any]:
    files = [(p, _significant_lines(p, p.suffix, min_chars))
             for p in iter_files(root, exts, ignores, include_tests)]
    files = [(p, lines) for p, lines in files if lines]
    clones = _find_clones(files, window, keep_boilerplate)
    in_scope = {str(p) for p, _ in files}
    if changed is not None:  # review mode: only clones that touch the change
        in_scope = {str(p) for p, _ in files if p.resolve() in changed}
        clones = [c for c in clones if c["a"]["file"] in in_scope or c["b"]["file"] in in_scope]
    significant = sum(len(lines) for p, lines in files if str(p) in in_scope)

    covered: set[tuple[str, int]] = set()
    for c in clones:
        for side in ("a", "b"):
            if c[side]["file"] not in in_scope:
                continue
            for ln in range(c[side]["start"], c[side]["end"] + 1):
                covered.add((c[side]["file"], ln))
    pct = round(100.0 * len(covered) / significant, 1) if significant else 0.0
    return {
        "changed_files": None if changed is None else len(in_scope),
        "files_scanned": len(files),
        "significant_lines": significant,
        "duplicate_blocks": len(clones),
        "duplicated_lines": len(covered),
        "duplication_pct": pct,
        "clones": clones,
    }


def render(report: dict[str, Any]) -> str:
    scope = ("" if report["changed_files"] is None
             else f" (reporting only clones that touch {report['changed_files']} changed files)")
    head = (f"scanned {report['files_scanned']} files{scope}, "
            f"{report['significant_lines']} significant lines\n"
            f"duplicate blocks: {report['duplicate_blocks']}   "
            f"duplicated lines: {report['duplicated_lines']} "
            f"(~{report['duplication_pct']}%)")
    if not report["clones"]:
        return head + "\n\nNo copy-paste duplication found above the threshold."
    parts = [head, ""]
    for n, c in enumerate(report["clones"], start=1):
        parts.append(
            f"[{n}] {c['lines']} duplicated lines\n"
            f"    A: {c['a']['file']}:{c['a']['start']}-{c['a']['end']}\n"
            f"    B: {c['b']['file']}:{c['b']['start']}-{c['b']['end']}\n"
            f"    | " + "\n    | ".join(c["snippet"].splitlines())
        )
    parts.append("\nConsider extracting shared logic into one function/module.")
    return "\n".join(parts)


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="dup_scan",
                                description="Find copy-paste duplication.")
    add_common_filter_args(p)
    p.add_argument("--min-lines", type=int, default=5,
                   help="minimum block length to flag (default 5)")
    p.add_argument("--min-chars", type=int, default=8,
                   help="ignore normalized lines shorter than this (default 8)")
    p.add_argument("--changed", metavar="REF",
                   help="report only clones involving files changed since REF (e.g. origin/main)")
    p.add_argument("--include-boilerplate", action="store_true",
                   help="also report blocks made only of imports or style declarations")
    args = p.parse_args(argv)

    root = resolve_root(args.path, "dup_scan")
    exts, ignores = resolve_filters(args.ext, args.ignore, DUP_EXTS)
    changed = changed_files(root, args.changed) if args.changed else None
    report = scan(root, exts, ignores, max(2, args.min_lines), args.min_chars,
                  args.include_tests, args.include_boilerplate, changed)
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render(report))
    if changed is not None and report["files_scanned"] and not report["changed_files"]:
        print(f"dup_scan: no scanned code file changed since {args.changed}; "
              "nothing to compare, this is not a clean result", file=sys.stderr)
        return 2
    return exit_code("dup_scan", root, report["files_scanned"])


if __name__ == "__main__":
    run_cli(main)
