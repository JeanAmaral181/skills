#!/usr/bin/env python3
"""Keyword search over the skill's data/*.csv (checks, licenses, functional groups, incidents).

Usage: python search.py "lockfile duplicado" [--domain checks] [--ecosystem expo] [--limit 5]
       python search.py --freshness [--max-age 90] [--today AAAA-MM-DD] [--json]
Domains: checks, licenses, functional-groups, incidents (default: all).

Why not grep: it ranks (BM25, stdlib only) and the name column of each row (check, group,
spdx, incident) weighs double, so "lockfile duplicado" finds the JS lockfile row before a
Gradle one that only says "Lockfile".

Other languages (Python, Go, Java, Swift, Ruby, Rust, PHP, .NET, Dart: the XL rows of
checks.csv) are secondary and stay out of the default search, so the Expo + Phoenix flow never
loads them. --ecosystem <prefix> (e.g. java, python) or --all-languages brings them in.
--ecosystem also keeps only checks of that ecosystem plus the cross-cutting ones (todos, ci,
infra, multi-repo).

--freshness lists the rows of checks.csv and licenses.csv whose checked_on (the day the
source page was last reopened) is empty, malformed, in the future or older than --max-age
days (default 90), grouped by source URL. Empty means "never checked": reopen before quoting.
Exit: 0 found / all fresh, 1 no match / stale rows, 2 bad input.
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import unicodedata

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
DOMAINS = ("checks", "licenses", "functional-groups", "incidents")
DATED = ("checks", "licenses")
NAME_FIELDS = ("check", "group", "spdx", "incident")
PRIMARY = ("expo", "js", "rn", "elixir", "hex", "mix", "phoenix")
CROSS_CUTTING = ("todos", "ci", "infra", "multi-repo")
FRESHNESS_DAYS = 90
K1, B = 1.5, 0.75


def normalize(text: str) -> list[str]:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", ascii_text.lower())


def load_rows(data_dir: str, domains: list[str]) -> list[tuple[str, dict]]:
    rows = []
    for domain in domains:
        path = os.path.join(data_dir, f"{domain}.csv")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", newline="") as handle:
            rows.extend((domain, row) for row in csv.DictReader(handle))
    return rows


def is_secondary(domain: str, row: dict) -> bool:
    ecosystem = row.get("ecosystem") or ""
    return domain == "checks" and ecosystem not in PRIMARY + CROSS_CUTTING


def keep(domain: str, row: dict, ecosystem, all_languages: bool) -> bool:
    if ecosystem:
        return domain != "checks" or (row.get("ecosystem") or "").startswith(ecosystem) or row.get("ecosystem") in CROSS_CUTTING
    return all_languages or not is_secondary(domain, row)


def document(row: dict) -> list[str]:
    words = normalize(" ".join(v or "" for k, v in row.items() if k != "checked_on"))
    return words + normalize(" ".join(row.get(k) or "" for k in NAME_FIELDS))


def rank(query: str, rows: list[tuple[str, dict]], limit: int) -> list[tuple[float, str, dict]]:
    docs = [document(row) for _, row in rows]
    if not docs:
        return []
    avg_len = sum(len(d) for d in docs) / len(docs)
    terms = normalize(query)
    doc_freq = {t: sum(1 for d in docs if t in d) for t in terms}
    scored = []
    for (domain, row), doc in zip(rows, docs):
        score = 0.0
        for term in terms:
            tf = doc.count(term)
            if not tf:
                continue
            idf = math.log(1 + (len(docs) - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5))
            score += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * len(doc) / avg_len))
        if score > 0:
            scored.append((score, domain, row))
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:limit]


def freshness(rows: list[tuple[str, dict]], today: dt.date, max_age: int) -> dict:
    """{source: [(domain, id, checked_on)]} for rows never checked, malformed, future or too old."""
    old = {}
    for domain, row in rows:
        checked = row.get("checked_on") or ""
        try:
            day = dt.date.fromisoformat(checked)
            fresh = day <= today and (today - day).days <= max_age
        except ValueError:
            fresh = False
        if not fresh:
            old.setdefault(row.get("source", ""), []).append((domain, row.get("id", ""), checked))
    return old


def render_freshness(old: dict, today: dt.date, max_age: int) -> str:
    if not old:
        return f"Todas as linhas foram conferidas há {max_age} dias ou menos (hoje {today.isoformat()})."
    count = sum(len(items) for items in old.values())
    out = [f"{count} linha(s) sem conferência, com data inválida ou com mais de {max_age} dias (hoje {today.isoformat()})."
           " Reabra a fonte antes de citar o comando ou a regra; conferiu, atualize o checked_on:"]
    for source in sorted(old):
        ids = ", ".join(f"{row_id} ({checked or 'não conferido'})" for _, row_id, checked in old[source])
        out.append(f"- {source}: {ids}")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="?")
    parser.add_argument("--domain", choices=DOMAINS)
    parser.add_argument("--ecosystem", help="prefixo do ecossistema (expo, js, elixir, hex, java, python...)")
    parser.add_argument("--all-languages", action="store_true", help="inclui as linhas de outras linguagens (XL)")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--data-dir", default=DATA_DIR)
    parser.add_argument("--freshness", action="store_true", help="lista linhas com checked_on vazio ou velho")
    parser.add_argument("--max-age", type=int, default=FRESHNESS_DAYS, help="dias para --freshness (padrão 90)")
    parser.add_argument("--today", help="data de hoje AAAA-MM-DD (padrão: hoje)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.freshness:
        try:
            today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        except ValueError:
            print(f"error: --today precisa ser AAAA-MM-DD, recebi {args.today!r}", file=sys.stderr)
            return 2
        if args.max_age < 0:
            print(f"error: --max-age precisa ser 0 ou mais, recebi {args.max_age}", file=sys.stderr)
            return 2
        old = freshness(load_rows(args.data_dir, list(DATED)), today, args.max_age)
        print(json.dumps(old, ensure_ascii=False, indent=2) if args.json else render_freshness(old, today, args.max_age))
        return 1 if old else 0
    if not args.query:
        parser.error("informe o tema da busca ou --freshness")
    domains = [args.domain] if args.domain else list(DOMAINS)
    ecosystem = (args.ecosystem or "").strip().lower() or None
    rows = [(d, r) for d, r in load_rows(args.data_dir, domains) if keep(d, r, ecosystem, args.all_languages)]
    results = rank(args.query, rows, args.limit)
    for score, domain, row in results:
        print(f"[{domain}] {score:.2f}")
        for key, value in row.items():
            if value:
                print(f"  {key}: {value}")
    if not results:
        print("no match (outras linguagens ficam fora: use --ecosystem <linguagem> ou --all-languages)")
    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
