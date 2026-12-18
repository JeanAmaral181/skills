"""Leak checks of validate_skills.py. Run from the repo root: python -m pytest scripts/tests -q"""
import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("validate_skills", ROOT / "scripts" / "validate_skills.py")
validate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate)


def scan(tmp_path, monkeypatch, files, denylist=""):
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.setattr(validate, "ROOT", tmp_path)
    monkeypatch.setenv("LEAK_DENYLIST", denylist)
    return validate.leak_errors()


def test_flags_local_path_real_email_secret_and_denylisted_name(tmp_path, monkeypatch):
    errors = scan(tmp_path, monkeypatch, {
        "skill/references/a.md": "rode em /" + "Users/fulano/projeto\ncontato: dono@empresa-real.com.br\n",
        "skill/scripts/x.py": 'KEY = "phc_' + "A" * 30 + '"\n',
        "skill/references/b.md": "auditoria do app AcmeFit\n",
    }, denylist="acmefit")
    joined = "\n".join(errors)
    assert "a.md:1: local machine path" in joined
    assert "a.md:2: real-looking e-mail" in joined
    assert "x.py:1: real-looking secret" in joined
    assert "b.md:1: name from the leak denylist" in joined


def test_fictional_data_and_planted_test_data_pass(tmp_path, monkeypatch):
    errors = scan(tmp_path, monkeypatch, {
        "skill/references/a.md": "fulano@example.com, caminho /Users/, (ex.: ~/projeto)\n",
        "skill/scripts/tests/test_x.py": 'TOKEN = "ghp_' + "B" * 36 + '"  # planted\nmail = "x@y.com"\n',
        "evals/fixtures/app/api.ts": 'const k = "phc_' + "C" * 30 + '";\n',
    })
    assert errors == [], errors
