#!/usr/bin/env python3
"""Keyword search over the skill's data/*.csv (bugs, recipes, tours).

Usage: python search.py "double tap duplicate" [--domain checks] [--limit 5]
Domains: bugs, recipes, tours (default: all).
Scores with BM25 over every column, stdlib only, so it runs anywhere the skill runs. The short
title column (`category` in bugs, `recipe` and `tour` in the others) counts 3 times: a word in the title
says what the row is about, the same word in a long how-to only says it is mentioned. Portuguese
and English stop words are dropped, so "quando o outro" does not outrank the symptom.
"""
import argparse
import csv
import math
import os
import re
import sys
import unicodedata

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
DOMAINS = ("bugs", "recipes", "tours")
K1, B = 1.5, 0.75
TITLE_FIELDS = ("category", "recipe", "tour")
TITLE_WEIGHT = 3
STOP_WORDS = set("""a o as os e de do da dos das em no na nos nas um uma uns umas que quando com sem por para pra
pro se ao aos ou mas mais ja nao foi ficou esta isso ele ela eu voce me the of and to in on is it when""".split())


def normalize(text: str) -> list[str]:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return [t for t in re.findall(r"[a-z0-9]+", ascii_text.lower()) if t not in STOP_WORDS]


def document(row: dict) -> list[str]:
    tokens = normalize(" ".join(v or "" for v in row.values()))
    for field in TITLE_FIELDS:
        tokens += normalize(row.get(field) or "") * (TITLE_WEIGHT - 1)
    return tokens


def load_rows(data_dir: str, domains: list[str]) -> list[tuple[str, dict]]:
    rows = []
    for domain in domains:
        path = os.path.join(data_dir, f"{domain}.csv")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", newline="") as handle:
            rows.extend((domain, row) for row in csv.DictReader(handle))
    return rows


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


def search(query: str, domains: list[str] | None = None, limit: int = 5, data_dir: str = DATA_DIR) -> list[dict]:
    """Rows (dicts, with a `_domain` key) ranked by BM25. What the skill calls from other scripts."""
    return [{**row, "_domain": domain} for _, domain, row in rank(query, load_rows(data_dir, domains or list(DOMAINS)), limit)]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--domain", choices=DOMAINS)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--data-dir", default=DATA_DIR)
    args = parser.parse_args(argv)
    domains = [args.domain] if args.domain else list(DOMAINS)
    results = rank(args.query, load_rows(args.data_dir, domains), args.limit)
    for score, domain, row in results:
        print(f"[{domain}] {score:.2f}")
        for key, value in row.items():
            if value:
                print(f"  {key}: {value}")
    if not results:
        print("no match")
    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
