#!/usr/bin/env python3
"""Mede os scanners das skills contra defeitos plantados em evals/fixtures/.

Uso: python3 scripts/score_seeded.py [--json] [--write-baseline] [--fixtures DIR] [--baseline ARQ]

Para cada fixture (pasta com defects.json e o código em repo/), roda em repo/ os scanners
listados em "scanners" com --json, normaliza cada achado em (regra, arquivo, linha) e casa com os defeitos esperados
pela mesma regra, mesmo arquivo e linha com tolerância de 2. Achado que não casa é falso
positivo; defeito que não casa é não detectado. Precisão = verdadeiros / achados e
recall = verdadeiros / esperados, somados por scanner em todas as fixtures.

O baseline (evals/baseline.json) é o que foi medido, não uma meta: exit 1 quando um
scanner fica abaixo dele em precisão ou recall, ou quando um scanner falha. Melhorou?
Rode com --write-baseline e commite o arquivo junto com a mudança.

Exit: 0 sem regressão, 1 regressão ou scanner com erro, 2 entrada inválida.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LINE_TOLERANCE = 2
TIMEOUT_S = 120

# Mensagens do detect_stack não têm id: a regra sai do texto. Texto novo vira "outro:..."
# e aparece como falso positivo até ganhar um nome aqui e um defeito no defects.json.
STACK_RULES = [
    ("mais de um gerenciador", "multiplos-gerenciadores"),
    ("sem lockfile", "sem-lockfile"),
    ("dependências por git", "dep-git"),
    ("overrides/resolutions", "overrides"),
    ("sem mix.lock", "sem-mix-lock"),
    ("dep git :", "dep-git-sem-ref"),
    ("está no .gitignore", "lock-ignorado"),
    ("policy sdkVersion", "runtime-sdkversion"),
    ("Node não está fixado", "node-sem-versao"),
    ("Elixir/OTP não estão fixados", "elixir-sem-versao"),
    ("sem Dependabot nem Renovate", "sem-bot"),
]
FILE_LINE = re.compile(r"^(.+?):(\d+)$")


def file_and_line(where, fixture):
    """'app.json:12' -> ('app.json', 12); caminho sem linha -> (caminho, 0); texto livre -> ('', 0)."""
    match = FILE_LINE.match(where or "")
    if match:
        return match.group(1), int(match.group(2))
    if where and (fixture / where).exists():
        return where, 0
    return "", 0


def relative(path, fixture):
    p = Path(path)
    return p.resolve().relative_to(fixture).as_posix() if p.is_absolute() else p.as_posix()


def line_of(fixture, name, needle):
    try:
        for number, line in enumerate((fixture / name).read_text(encoding="utf-8").splitlines(), 1):
            if needle in line:
                return number
    except OSError:
        pass
    return 0


def adapt_ugly(data, fixture):
    return [(h["rule"], h["file"], h["line"]) for h in data]


def adapt_onboarding(data, fixture):
    return [(h["rule"], h["file"], h["line"]) for h in data["findings"]]


def adapt_pii(data, fixture):
    return [(h["id"], h["arquivo"], h["linha"]) for h in data["achados"]]


def adapt_preflight(data, fixture):
    return [(h["id"], *file_and_line(h.get("evidence", ""), fixture)) for h in data["findings"]]


def adapt_cost(data, fixture):
    out = [(s["servico"], s["arquivo"], s["linha"]) for service in data["servicos"] for s in service["sinais"]]
    for drain in data["ralos"]:
        for where in drain["onde"]:
            out.append((f"ralo:{drain['alavanca']}", *file_and_line(where, fixture)))
    return out


def adapt_stack(data, fixture):
    out = []
    for repo in data["repos"]:
        for text in repo["findings"]:
            rule = next((rid for needle, rid in STACK_RULES if needle in text), "outro:" + text[:40])
            head = text.split(": ", 1)[0]
            out.append((rule, head if " " not in head and (fixture / head).exists() else "", 0))
    return out


def adapt_expo(data, fixture):
    out = [("sdk-desalinhado", "package.json", line_of(fixture, "package.json", f'"{m["package"]}"'))
           for m in data["mismatches"]]
    out += [("duplicata-nativa", name, 0) for name in data["duplicates"]]
    if data["hermes_v1_regression_risk"]:
        out.append(("hermes-v1", "package.json", line_of(fixture, "package.json", '"expo"')))
    return out


def adapt_dup(data, fixture):
    return [("clone", relative(c[side]["file"], fixture), c[side]["start"]) for c in data["clones"] for side in ("a", "b")]


# nome -> (script relativo à raiz do repo, adaptador da saída --json)
SCANNERS = {
    "ugly_scan": ("ceo-bug-bash/scripts/ugly_scan.py", adapt_ugly),
    "onboarding_scan": ("ceo-onboarding/scripts/onboarding_scan.py", adapt_onboarding),
    "pii_scan": ("ceo-privacy/scripts/pii_scan.py", adapt_pii),
    "preflight": ("ceo-ship/scripts/preflight.py", adapt_preflight),
    "cost_inventory": ("ceo-cost/scripts/cost_inventory.py", adapt_cost),
    "detect_stack": ("ceo-deps/scripts/detect_stack.py", adapt_stack),
    "expo_check": ("ceo-deps/scripts/expo_check.py", adapt_expo),
    "dup_scan": ("ceo-code-review/scripts/dup_scan.py", adapt_dup),
}


def run_scanner(name, fixture, extra_args):
    """Achados normalizados, ou levanta RuntimeError com o motivo."""
    script, adapt = SCANNERS[name]
    args = [a.replace("{fixture}", str(fixture)) for a in extra_args]
    cmd = [sys.executable, str(REPO / script), str(fixture), *args, "--json"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=REPO)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"passou de {TIMEOUT_S}s") from None
    # Vários scanners saem com 1 quando acham algo: vale a saída JSON, não o exit code.
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        raise RuntimeError(f"saída não é JSON (exit {proc.returncode}): {proc.stderr.strip()[:200]}") from None
    try:
        found = adapt(data, fixture)
    except (KeyError, TypeError, ValueError) as error:
        raise RuntimeError(f"formato do --json mudou: {error!r}") from None
    # sem set(): achado repetido conta duas vezes e derruba a precisão, como deve
    return sorted(found, key=lambda f: (f[1], f[2], f[0]))


def match(defects, findings):
    """(verdadeiros, falsos positivos, não detectados). Cada achado casa com um defeito só.

    Os pares mais próximos casam primeiro, então a ordem do defects.json não muda o resultado.
    """
    pairs = sorted((abs(f[2] - d["linha"]), di, fi) for di, d in enumerate(defects) for fi, f in enumerate(findings)
                   if f[0] == d["regra"] and f[1] == d["arquivo"] and abs(f[2] - d["linha"]) <= LINE_TOLERANCE)
    used_d, used_f = set(), set()
    for _, di, fi in pairs:
        if di not in used_d and fi not in used_f:
            used_d.add(di)
            used_f.add(fi)
    hits = [d for i, d in enumerate(defects) if i in used_d]
    missed = [d for i, d in enumerate(defects) if i not in used_d]
    return hits, [f for i, f in enumerate(findings) if i not in used_f], missed


def load_fixture(path):
    spec = json.loads((path / "defects.json").read_text(encoding="utf-8"))
    unknown = [s for s in spec["scanners"] if s not in SCANNERS]
    unknown += [d["scanner"] for d in spec["defects"] if d["scanner"] not in spec["scanners"]]
    if unknown:
        raise ValueError(f"{path.name}/defects.json: scanner desconhecido ou fora de 'scanners': {sorted(set(unknown))}")
    ids = [d["id"] for d in spec["defects"]]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path.name}/defects.json: id repetido")
    return spec


def ratio(part, whole):
    return round(part / whole, 3) if whole else None


def score(fixtures_dir):
    fixtures = sorted(p for p in fixtures_dir.iterdir() if (p / "defects.json").is_file() and (p / "repo").is_dir())
    if not fixtures:
        raise ValueError(f"nenhuma fixture com defects.json e repo/ em {fixtures_dir}")
    report = {}
    for fixture in fixtures:
        spec = load_fixture(fixture)
        # O código fica em repo/: defects.json ao lado não é lido pelos scanners.
        repo = (fixture / "repo").resolve()
        for name in spec["scanners"]:
            row = report.setdefault(name, {"esperados": 0, "achados": 0, "verdadeiros": 0, "falsos_positivos": [],
                                           "nao_detectados": [], "erros": []})
            expected = [d for d in spec["defects"] if d["scanner"] == name]
            row["esperados"] += len(expected)
            try:
                found = run_scanner(name, repo, spec.get("args", {}).get(name, []))
            except RuntimeError as error:
                row["erros"].append(f"{fixture.name}: {error}")
                row["nao_detectados"] += [d["id"] for d in expected]
                continue
            hits, false_pos, missed = match(expected, found)
            row["achados"] += len(found)
            row["verdadeiros"] += len(hits)
            row["falsos_positivos"] += [f"{fixture.name}/{f[1] or '(repo)'}:{f[2]} {f[0]}" for f in false_pos]
            row["nao_detectados"] += [d["id"] for d in missed]
    for row in report.values():
        row["precisao"] = ratio(row["verdadeiros"], row["achados"])
        row["recall"] = ratio(row["verdadeiros"], row["esperados"])
    return dict(sorted(report.items()))


def regressions(report, baseline):
    out = []
    for name, row in report.items():
        if row["erros"]:
            out.append(f"{name}: erro ao rodar ({'; '.join(row['erros'])})")
        base = baseline.get(name)
        if base is None:
            out.append(f"{name}: sem baseline (rode --write-baseline)")
            continue
        for metric in ("precisao", "recall"):
            now, before = row[metric], base.get(metric)
            if before is not None and (now is None or now < before):
                out.append(f"{name}: {metric} caiu de {before} para {now}")
    return out


def render(report, problems):
    lines = []
    for name, row in report.items():
        p = "-" if row["precisao"] is None else f"{row['precisao']:.3f}"
        r = "-" if row["recall"] is None else f"{row['recall']:.3f}"
        lines.append(f"{name}: esperados {row['esperados']}, achados {row['achados']}, verdadeiros {row['verdadeiros']}, "
                     f"precisão {p}, recall {r}")
        lines += [f"  falso positivo: {fp}" for fp in row["falsos_positivos"]]
        lines += [f"  não detectado: {d}" for d in row["nao_detectados"]]
        lines += [f"  erro: {e}" for e in row["erros"]]
    lines.append("")
    lines += [f"REGRESSÃO {p}" for p in problems] or ["Sem regressão contra o baseline."]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--write-baseline", action="store_true", help="grava o resultado medido como novo baseline")
    parser.add_argument("--fixtures", default=str(REPO / "evals" / "fixtures"))
    parser.add_argument("--baseline", default=str(REPO / "evals" / "baseline.json"))
    args = parser.parse_args(argv)
    try:
        report = score(Path(args.fixtures))
    except (OSError, ValueError, KeyError) as error:
        print(f"erro: {error}", file=sys.stderr)
        return 2
    baseline_path = Path(args.baseline)
    if args.write_baseline:
        if any(row["erros"] for row in report.values()):
            print("erro: scanner com erro; baseline não gravado", file=sys.stderr)
            return 1
        keep = ("esperados", "achados", "verdadeiros", "precisao", "recall")
        baseline_path.write_text(json.dumps({n: {k: r[k] for k in keep} for n, r in report.items()},
                                            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.is_file() else {}
    problems = regressions(report, baseline)
    if args.json:
        print(json.dumps({"scanners": report, "regressoes": problems}, ensure_ascii=False, indent=2))
    else:
        print(render(report, problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
