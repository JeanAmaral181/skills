import json
import os
import subprocess
import sys

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(tool, *args, env=None):
    result = subprocess.run([sys.executable, os.path.join(SCRIPTS, tool), *args],
                            capture_output=True, text=True, env={**os.environ, **(env or {})})
    return result


def test_dup_scan_finds_copied_block(tmp_path):
    block = "".join(f"    total = total + item.value * {i}\n" for i in range(8))
    for name in ("a.py", "b.py"):
        (tmp_path / name).write_text(f"def f(items):\n    total = 0\n{block}    return total\n")
    result = run("dup_scan.py", str(tmp_path), "--min-lines", "5", "--json")
    assert result.returncode in (0, 1), result.stderr
    payload = json.loads(result.stdout)
    assert "a.py" in result.stdout and "b.py" in result.stdout, payload


def test_context_map_lists_symbols(tmp_path):
    (tmp_path / "m.py").write_text("def used():\n    return 1\n\ndef caller():\n    return used()\n")
    result = run("context_map.py", str(tmp_path), "--json")
    assert result.returncode == 0, result.stderr
    assert "used" in result.stdout and "caller" in result.stdout


def test_cortex_remember_and_search_roundtrip(tmp_path):
    db = str(tmp_path / "c.db")
    remembered = run("cortex.py", "--db", db, "remember", "Req client lives in lib/app/http.ex", "--kind", "convention")
    assert remembered.returncode == 0, remembered.stderr
    found = run("cortex.py", "--db", db, "--json", "search", "Req client")
    assert found.returncode == 0, found.stderr
    assert "lib/app/http.ex" in found.stdout


def test_scanners_ignore_dirs_only_below_the_scanned_root(tmp_path):
    repo = tmp_path / "build" / "app"  # repo cloned inside ~/build/
    (repo / "dist").mkdir(parents=True)
    (repo / "m.py").write_text("def used():\n    return 1\n\ndef caller():\n    return used()\n")
    (repo / "dist" / "bundle.py").write_text("def generated():\n    return 2\n")
    result = run("context_map.py", str(repo), "--json")
    assert result.returncode == 0, result.stderr
    files = json.loads(result.stdout)["loc_by_file"]
    assert list(files) == ["m.py"]


def test_scanners_exit_2_when_nothing_was_scanned(tmp_path):
    (tmp_path / "notes.txt").write_text("not code\n")
    for tool in ("dup_scan.py", "context_map.py"):
        result = run(tool, str(tmp_path))
        assert result.returncode == 2, tool
        assert "0 files scanned" in result.stderr and "not a clean result" in result.stderr


def test_cortex_update_refuses_secret_like_remember(tmp_path):
    db = str(tmp_path / "c.db")
    created = json.loads(run("cortex.py", "--db", db, "--json", "remember", "Req client lives in http.ex").stdout)
    leaked = run("cortex.py", "--db", db, "update", created["uid"], "--text", "api_key = sk_live_abcdef123456")
    assert leaked.returncode == 1 and "secret" in leaked.stderr
    found = run("cortex.py", "--db", db, "--json", "recall", created["uid"])
    assert "sk_live" not in found.stdout
    forced = run("cortex.py", "--db", db, "update", created["uid"], "--text", "api_key = sk_live_abcdef123456", "--force")
    assert forced.returncode == 0, forced.stderr


def test_cortex_default_store_is_per_project(tmp_path):
    env = _clean_env(tmp_path)
    for name in ("a", "b"):
        (tmp_path / name / "src").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(tmp_path / name)], check=True)
    def cortex(cwd, *args, extra=None):
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, "cortex.py"), *args], cwd=cwd,
                              capture_output=True, text=True, env={**env, **(extra or {})})
    assert cortex(tmp_path / "a" / "src", "remember", "cliente A usa Stripe").returncode == 0
    assert (tmp_path / "a" / ".cortex" / "cortex.db").exists()
    assert (tmp_path / "a" / ".cortex" / ".gitignore").read_text() == "*\n"
    status = subprocess.run(["git", "status", "--porcelain"], cwd=tmp_path / "a", capture_output=True, text=True).stdout
    assert ".cortex" not in status
    assert "Stripe" not in cortex(tmp_path / "b", "--json", "search", "Stripe").stdout
    shared = {"CORTEX_HOME": str(tmp_path / "shared")}
    assert cortex(tmp_path / "a", "remember", "global note", extra=shared).returncode == 0
    assert "global note" in cortex(tmp_path / "b", "--json", "search", "global", extra=shared).stdout


def _git(cwd, *args):
    subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *args],
                   cwd=cwd, check=True, capture_output=True)


def _clean_env(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("CORTEX_HOME", "CORTEX_DB")}
    env["HOME"] = str(tmp_path / "home")  # no ~/.ceo/profile.md leaking in from the real machine
    return env


def _cortex(cwd, env, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, "cortex.py"), *args], cwd=cwd,
                          capture_output=True, text=True, env=env)


def test_cortex_reading_never_creates_a_store(tmp_path):
    env = _clean_env(tmp_path)
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    for args in (["search", "auth"], ["--json", "search", "auth"], ["recall", "m_00000000"],
                 ["list"], ["neighbors", "m_00000000"], ["stats"], ["export"]):
        result = _cortex(repo, env, *args)
        assert result.returncode == 0, (args, result.stderr)
        assert "no store" in result.stderr
    assert json.loads(_cortex(repo, env, "--json", "search", "auth").stdout) == []
    assert not (repo / ".cortex").exists()


def test_cortex_respects_read_only_config(tmp_path):
    env = _clean_env(tmp_path)
    repo = tmp_path / "repo"
    (repo / ".ceo").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".ceo" / "config.md").write_text("```yaml\nrepos:\n  - path: .\n    read_only: true\n```\n")
    refused = _cortex(repo, env, "remember", "screens never import the db client")
    assert refused.returncode == 1 and "read_only" in refused.stderr and "CORTEX_HOME" in refused.stderr
    assert not (repo / ".cortex").exists()
    inside = _cortex(repo, {**env, "CORTEX_HOME": str(repo / "mem")}, "remember", "x convention")
    assert inside.returncode == 1 and not (repo / "mem").exists()
    outside = {**env, "CORTEX_HOME": str(tmp_path / "global")}
    assert _cortex(repo, outside, "remember", "screens never import the db client").returncode == 0
    assert "db client" in _cortex(repo, outside, "--json", "search", "db client").stdout


def test_cortex_read_only_in_profile_cannot_be_overridden(tmp_path):
    env = _clean_env(tmp_path)
    (tmp_path / "home" / ".ceo").mkdir(parents=True)
    (tmp_path / "home" / ".ceo" / "profile.md").write_text("read_only: true\n")
    repo = tmp_path / "repo"
    (repo / ".ceo").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".ceo" / "config.md").write_text("read_only: false\n")
    assert _cortex(repo, env, "remember", "a note").returncode == 1
    assert not (repo / ".cortex").exists()


def test_context_map_skips_tests_by_default(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "__tests__").mkdir()
    (tmp_path / "test").mkdir()
    (tmp_path / "src" / "api.ts").write_text("export function fetchOrders() {\n  return 1\n}\n")
    helper_calls = "renderWithProviders()\n" * 30
    (tmp_path / "src" / "__tests__" / "helpers.ts").write_text(
        "export function renderWithProviders() {\n  return 1\n}\n" + helper_calls)
    (tmp_path / "src" / "orders.test.ts").write_text(helper_calls)
    (tmp_path / "test" / "orders_test.exs").write_text("defmodule OrdersTest do\nend\n")
    default = json.loads(run("context_map.py", str(tmp_path), "--ext", ".ts,.exs", "--json").stdout)
    assert list(default["loc_by_file"]) == ["src/api.ts"]
    assert "renderWithProviders" not in json.dumps(default["symbols"])
    with_tests = json.loads(run("context_map.py", str(tmp_path), "--ext", ".ts,.exs", "--json",
                                "--include-tests").stdout)
    assert len(with_tests["loc_by_file"]) == 4
    text = run("context_map.py", str(tmp_path), "--include-tests").stdout
    assert "not real references" in text


def _block(tag):
    return "".join(f"    total = total + item.{tag} * {i}\n" for i in range(8))


def test_dup_scan_changed_reports_only_clones_touching_the_diff(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "old_a.py").write_text(f"def f(items):\n    total = 0\n{_block('legacy')}    return total\n")
    (repo / "old_b.py").write_text(f"def g(items):\n    total = 0\n{_block('legacy')}    return total\n")
    (repo / "lib.py").write_text(f"def h(items):\n    total = 0\n{_block('value')}    return total\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    (repo / "new_helper.py").write_text(f"def k(items):\n    total = 0\n{_block('value')}    return total\n")
    full = json.loads(run("dup_scan.py", str(repo), "--json").stdout)
    assert full["duplicate_blocks"] == 2 and full["changed_files"] is None
    result = run("dup_scan.py", str(repo), "--changed", "HEAD", "--json")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["changed_files"] == 1 and report["duplicate_blocks"] == 1
    pair = {os.path.basename(report["clones"][0][s]["file"]) for s in ("a", "b")}
    assert pair == {"lib.py", "new_helper.py"}
    (repo / "new_helper.py").unlink()
    nothing = run("dup_scan.py", str(repo), "--changed", "HEAD")
    assert nothing.returncode == 2 and "not a clean result" in nothing.stderr
    bad = run("dup_scan.py", str(tmp_path / "repo"), "--changed", "no-such-ref")
    assert bad.returncode == 1 and "valid ref" in bad.stderr


def test_dup_scan_skips_boilerplate_and_tests_by_default(tmp_path):
    imports = "".join(f"import {{ Thing{i} }} from './module{i}';\n" for i in range(8))
    styles = ("const styles = StyleSheet.create({\n  container: {\n    flexDirection: 'row',\n"
              "    alignItems: 'center',\n    paddingHorizontal: 16,\n    backgroundColor: '#fff',\n"
              "    borderRadius: 12,\n  },\n});\n")
    for name in ("a.tsx", "b.tsx"):
        (tmp_path / name).write_text(imports + "\n" + styles)
    (tmp_path / "__tests__").mkdir()
    for name in ("x.test.ts", "__tests__/y.ts"):
        (tmp_path / name).write_text(_block("value").replace("    ", "  ") + "\n")
    quiet = json.loads(run("dup_scan.py", str(tmp_path), "--json").stdout)
    assert quiet["duplicate_blocks"] == 0, quiet["clones"]
    assert quiet["files_scanned"] == 2
    loud = json.loads(run("dup_scan.py", str(tmp_path), "--json", "--include-boilerplate",
                          "--include-tests").stdout)
    assert loud["files_scanned"] == 4 and loud["duplicate_blocks"] >= 2


def test_scanners_cover_elixir_and_cpp_enum_class(tmp_path):
    (tmp_path / "lib").mkdir()
    (tmp_path / "test").mkdir()
    (tmp_path / "lib" / "orders.ex").write_text(
        "defmodule Shop.Orders do\n  def list_orders(user), do: fetch(user)\n"
        "  defp fetch(user), do: user\nend\n")
    (tmp_path / "lib" / "orders_live.ex").write_text("Shop.Orders.list_orders(1)\nOrders\n")
    (tmp_path / "test" / "orders_test.exs").write_text("defmodule Shop.OrdersTest do\nend\n")
    for gen in ("deps/phoenix/lib", "_build/dev/lib"):
        (tmp_path / gen).mkdir(parents=True)
        (tmp_path / gen / "x.ex").write_text("defmodule Dep do\nend\n")
    (tmp_path / "trace.h").write_text("enum class StepMode {\n  Into,\n};\nStepMode m;\n")
    m = json.loads(run("context_map.py", str(tmp_path), "--json").stdout)
    assert sorted(m["loc_by_file"]) == ["lib/orders.ex", "lib/orders_live.ex", "trace.h"]
    names = {(s["name"], s["kind"]) for s in m["symbols"]}
    assert {("Orders", "class"), ("list_orders", "func"), ("fetch", "func"), ("StepMode", "type")} <= names
    assert "class" not in {s["name"] for s in m["symbols"]}
    block = "".join(f"    total = total + item.value * {i} # sum\n" for i in range(8))
    for name in ("a.ex", "b.exs"):
        (tmp_path / "lib" / name).write_text(f"def f(items) do\n{block}end\n")
    report = json.loads(run("dup_scan.py", str(tmp_path / "lib"), "--json").stdout)
    assert report["duplicate_blocks"] == 1, report["clones"]
