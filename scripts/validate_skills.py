#!/usr/bin/env python3
"""Checks every skill folder before publishing: frontmatter, size limits and marketplace entries."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DANGEROUS = re.compile(r"\|\s*(ba|z)?sh\b|rm\s+-rf\s+[/~]|\$\((curl|wget)|base64\s+(-d|--decode)|ignore (all|previous|the above) instructions", re.I)
MAX_NAME, MAX_DESCRIPTION, MAX_COMPATIBILITY, MAX_SKILL_LINES = 64, 1024, 500, 500

# The repo is public: nothing from a real project, person or machine may land in it.
# Generic patterns live here; names of real projects live only in a local, untracked
# denylist (.git/info/leak-denylist, one per line) or in the LEAK_DENYLIST secret in CI.
LOCAL_PATH = re.compile(r"/Users/[A-Za-z][\w.-]*/|/home/[a-z][\w-]*/|C:\\Users\\")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b")
FICTIONAL_DOMAINS = {"example.com", "example.org", "example.net", "test.local", "exemplo.com", "empresa.com",
                     "users.noreply.github.com", "anthropic.com"}
REAL_SECRET = re.compile(r"phc_[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9-]{20,}|sk-proj-[A-Za-z0-9-]{20,}|"
                         r"ghp_[A-Za-z0-9]{36}|xox[bp]-[0-9A-Za-z-]{20,}|AIza[0-9A-Za-z_-]{35}")
TEXT_SUFFIXES = {".md", ".py", ".csv", ".json", ".yml", ".yaml", ".js", ".mjs", ".ts", ".tsx", ".ex", ".exs",
                 ".sh", ".txt", ".toml", ".plist", ".xml", ".kt", ".swift", ".gradle", ""}


def frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return None
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def main():
    errors = []
    skill_dirs = sorted(p.parent for p in ROOT.glob("*/SKILL.md"))
    for skill in skill_dirs:
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        fields = frontmatter(text)
        where = f"{skill.name}/SKILL.md"
        if fields is None:
            errors.append(f"{where}: missing YAML frontmatter")
            continue
        name, description = fields.get("name", ""), fields.get("description", "")
        if name != skill.name:
            errors.append(f"{where}: name '{name}' must match the folder name")
        if not NAME_RE.match(name) or len(name) > MAX_NAME:
            errors.append(f"{where}: name must be kebab-case, up to {MAX_NAME} chars")
        if not description or len(description) > MAX_DESCRIPTION:
            errors.append(f"{where}: description must have 1 to {MAX_DESCRIPTION} chars (has {len(description)})")
        if len(fields.get("compatibility", "")) > MAX_COMPATIBILITY:
            errors.append(f"{where}: compatibility over {MAX_COMPATIBILITY} chars")
        if text.count("\n") > MAX_SKILL_LINES:
            errors.append(f"{where}: over {MAX_SKILL_LINES} lines, move detail to references/")
        for ref in re.findall(r"`((?:references|scripts|assets|agents|data)/[\w./-]+)`", text):
            if not (skill / ref).exists():
                errors.append(f"{where}: points to missing file {ref}")
        for data_file in sorted(skill.glob("data/*.csv")):
            with data_file.open(encoding="utf-8") as handle:
                header = next(csv.reader(handle), [])
            if "source" not in header:
                errors.append(f"{skill.name}/data/{data_file.name}: needs a 'source' column")
            with data_file.open(encoding="utf-8") as handle:
                for line_number, line in enumerate(handle, start=1):
                    if DANGEROUS.search(line):
                        errors.append(f"{skill.name}/data/{data_file.name}:{line_number}: pipe-to-shell, destructive command or injected instruction in data")

    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    listed = {path.removeprefix("./") for plugin in marketplace["plugins"] for path in plugin["skills"]}
    for skill in skill_dirs:
        if skill.name not in listed:
            errors.append(f".claude-plugin/marketplace.json: {skill.name} is not listed")
    for name in listed - {s.name for s in skill_dirs}:
        errors.append(f".claude-plugin/marketplace.json: {name} has no SKILL.md")

    errors.extend(leak_errors())
    import subprocess
    sync = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_config_examples.py"), "--check"],
                          capture_output=True, text=True)
    errors.extend(line for line in sync.stdout.splitlines() if line)

    for error in errors:
        print(f"error: {error}")
    print(f"{len(skill_dirs)} skills checked, {len(errors)} errors")
    return 1 if errors else 0


def denylist():
    import os
    import subprocess
    names = [n.strip() for n in os.environ.get("LEAK_DENYLIST", "").split(",")]
    try:
        local = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-path", "info/leak-denylist"],
                               cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if local and Path(local).exists():
            names += [n.strip() for n in Path(local).read_text(encoding="utf-8").splitlines()]
    except OSError:
        pass
    names = [n for n in names if n and not n.startswith("#")]
    return re.compile(r"(?i)\b(" + "|".join(map(re.escape, names)) + r")\b") if names else None


def publishable_files():
    import subprocess
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [ROOT / line for line in out.stdout.splitlines() if (ROOT / line).is_file()]


def leak_errors():
    errors, banned = [], denylist()
    for path in publishable_files():
        if path.suffix not in TEXT_SUFFIXES or path.stat().st_size > 2_000_000:
            continue
        rel = path.relative_to(ROOT).as_posix()
        planted = "/tests/" in f"/{rel}" or "/fixtures/" in f"/{rel}"  # fake secrets are planted on purpose there
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(lines, start=1):
            where = f"{rel}:{number}"
            if banned and banned.search(line):
                errors.append(f"{where}: name from the leak denylist (real project, company or person)")
            if LOCAL_PATH.search(line):
                errors.append(f"{where}: local machine path; use a generic path")
            for match in ([] if planted else EMAIL.finditer(line)):  # planted e-mails test the PII scanners
                if match.group(1).lower() not in FICTIONAL_DOMAINS:
                    errors.append(f"{where}: real-looking e-mail; use @example.com")
            if not planted and REAL_SECRET.search(line):
                errors.append(f"{where}: real-looking secret")
    return errors


if __name__ == "__main__":
    sys.exit(main())
