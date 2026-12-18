import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import score_seeded as ss  # noqa: E402


def defect(regra, arquivo, linha, id_="D1", scanner="ugly_scan"):
    return {"id": id_, "scanner": scanner, "regra": regra, "arquivo": arquivo, "linha": linha}


def test_match_uses_rule_file_and_line_tolerance():
    defects = [defect("money-tofixed", "a.tsx", 10, "D1"), defect("english-ui", "a.tsx", 20, "D2")]
    findings = [("money-tofixed", "a.tsx", 12), ("english-ui", "b.tsx", 20), ("english-ui", "a.tsx", 23)]
    hits, false_pos, missed = ss.match(defects, findings)
    assert [d["id"] for d in hits] == ["D1"]
    assert [d["id"] for d in missed] == ["D2"]  # outro arquivo e linha fora de ±2 não contam
    assert sorted(false_pos) == [("english-ui", "a.tsx", 23), ("english-ui", "b.tsx", 20)]


def test_one_finding_matches_one_defect_only():
    defects = [defect("clone", "a.ts", 5, "D1"), defect("clone", "a.ts", 6, "D2")]
    hits, false_pos, missed = ss.match(defects, [("clone", "a.ts", 5)])
    assert len(hits) == 1 and len(missed) == 1 and not false_pos


def test_match_does_not_depend_on_defect_order():
    defects = [defect("x", "a.ts", 12, "D1"), defect("x", "a.ts", 10, "D2")]
    hits, false_pos, missed = ss.match(defects, [("x", "a.ts", 10), ("x", "a.ts", 13)])
    assert len(hits) == 2 and not false_pos and not missed


def test_duplicate_findings_are_counted(tmp_path, monkeypatch):
    monkeypatch.setitem(ss.SCANNERS, "ugly_scan", (ss.SCANNERS["ugly_scan"][0], lambda data, fx: [("x", "a", 1)] * 2))
    make_fixture(tmp_path, [])
    assert len(ss.run_scanner("ugly_scan", (tmp_path / "fx" / "repo").resolve(), [])) == 2


def test_preflight_evidence_becomes_file_and_line(tmp_path):
    (tmp_path / "eas.json").write_text("{}")
    data = {"findings": [{"id": "OTA02", "evidence": "app.json:6"}, {"id": "VER03", "evidence": "eas.json"},
                         {"id": "PRV01", "evidence": "código do app"}]}
    assert ss.adapt_preflight(data, tmp_path) == [("OTA02", "app.json", 6), ("VER03", "eas.json", 0), ("PRV01", "", 0)]


def test_stack_text_maps_to_rule_and_unknown_text_is_kept(tmp_path):
    (tmp_path / "mix.exs").write_text("")
    data = {"repos": [{"findings": ["mix.exs: sem mix.lock commitado", "Node não está fixado (.nvmrc)",
                                    "mensagem nova qualquer"]}]}
    rules = ss.adapt_stack(data, tmp_path)
    assert ("sem-mix-lock", "mix.exs", 0) in rules
    assert ("node-sem-versao", "", 0) in rules
    assert any(r[0].startswith("outro:") for r in rules)


def test_dup_paths_are_relative_to_fixture(tmp_path):
    data = {"clones": [{"a": {"file": str(tmp_path / "x" / "a.ts"), "start": 3},
                        "b": {"file": str(tmp_path / "b.ts"), "start": 9}}]}
    assert ss.adapt_dup(data, tmp_path.resolve()) == [("clone", "x/a.ts", 3), ("clone", "b.ts", 9)]


def test_regressions_flag_drop_error_and_missing_baseline():
    report = {"a": {"precisao": 0.5, "recall": 1.0, "erros": []},
              "b": {"precisao": None, "recall": 0.0, "erros": ["fx: saída não é JSON"]},
              "c": {"precisao": 1.0, "recall": 1.0, "erros": []}}
    baseline = {"a": {"precisao": 0.9, "recall": 1.0}, "b": {"precisao": 1.0, "recall": 0.0}}
    problems = ss.regressions(report, baseline)
    assert any(p.startswith("a: precisao caiu") for p in problems)
    assert any(p.startswith("b: erro") for p in problems)
    assert any(p.startswith("b: precisao caiu") for p in problems)  # sem achado nenhum não passa
    assert any(p.startswith("c: sem baseline") for p in problems)


def test_improvement_is_not_a_regression():
    report = {"a": {"precisao": 1.0, "recall": 1.0, "erros": []}}
    assert ss.regressions(report, {"a": {"precisao": 0.5, "recall": None}}) == []


def make_fixture(root, defects, scanners=("ugly_scan",)):
    repo = root / "fx" / "repo"
    repo.mkdir(parents=True)
    (repo / "tela.tsx").write_text('export const T = () => <Text>Loading...</Text>;\n'
                                   'export const U = () => <Text>Carregando...</Text>;\n')
    (root / "fx" / "defects.json").write_text(json.dumps({"scanners": list(scanners), "defects": defects}))
    return root


def test_end_to_end_with_real_scanner_and_baseline(tmp_path, capsys):
    fixtures = make_fixture(tmp_path, [defect("english-ui", "tela.tsx", 1)])
    baseline = tmp_path / "baseline.json"
    assert ss.main(["--fixtures", str(fixtures), "--baseline", str(baseline), "--write-baseline", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    row = out["scanners"]["ugly_scan"]
    assert (row["esperados"], row["verdadeiros"], row["precisao"], row["recall"]) == (1, 1, 1.0, 1.0)
    assert json.loads(baseline.read_text())["ugly_scan"]["recall"] == 1.0

    baseline.write_text(json.dumps({"ugly_scan": {"precisao": 1.0, "recall": 1.0}}))
    (fixtures / "fx" / "repo" / "tela.tsx").write_text('export const U = () => <Text>Carregando...</Text>;\n')
    assert ss.main(["--fixtures", str(fixtures), "--baseline", str(baseline)]) == 1
    assert "recall caiu" in capsys.readouterr().out


def test_unknown_scanner_is_bad_input(tmp_path, capsys):
    fixtures = make_fixture(tmp_path, [], scanners=("nao_existe",))
    assert ss.main(["--fixtures", str(fixtures), "--baseline", str(tmp_path / "b.json")]) == 2
    assert "scanner desconhecido" in capsys.readouterr().err


def test_scanner_error_is_reported_not_hidden(tmp_path, monkeypatch, capsys):
    fixtures = make_fixture(tmp_path, [defect("english-ui", "tela.tsx", 1)])
    monkeypatch.setitem(ss.SCANNERS, "ugly_scan", ("scripts/nao-existe.py", ss.adapt_ugly))
    assert ss.main(["--fixtures", str(fixtures), "--baseline", str(tmp_path / "b.json")]) == 1
    assert "saída não é JSON" in capsys.readouterr().out


def test_path_outside_fixture_is_scanner_error(tmp_path, monkeypatch, capsys):
    fixtures = make_fixture(tmp_path, [])
    outside = {"clones": [{"a": {"file": "/fora/a.ts", "start": 1}, "b": {"file": "/fora/b.ts", "start": 1}}]}
    monkeypatch.setitem(ss.SCANNERS, "ugly_scan", (ss.SCANNERS["ugly_scan"][0], lambda data, fx: ss.adapt_dup(outside, fx)))
    assert ss.main(["--fixtures", str(fixtures), "--baseline", str(tmp_path / "b.json")]) == 1
    assert "formato do --json mudou" in capsys.readouterr().out


@pytest.mark.parametrize("name", sorted(ss.SCANNERS))
def test_every_registered_scanner_exists(name):
    assert (ss.REPO / ss.SCANNERS[name][0]).is_file()


def test_repo_fixtures_are_small_and_valid():
    root = ss.REPO / "evals" / "fixtures"
    files = [p for p in root.rglob("*") if p.is_file()]
    assert len(files) <= 50 and sum(p.stat().st_size for p in files) <= 200 * 1024
    for spec_path in root.glob("*/defects.json"):
        spec = ss.load_fixture(spec_path.parent)
        for d in spec["defects"]:
            assert d["arquivo"] == "" or (spec_path.parent / "repo" / d["arquivo"]).is_file(), d["id"]
