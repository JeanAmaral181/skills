"""Tests for ugly_scan. Run from scripts/: python -m pytest -q tests"""
import json
import os
import subprocess
import sys

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, "ugly_scan.py"), *args], capture_output=True, text=True)


def test_repo_inside_a_build_folder_is_still_scanned(tmp_path):
    repo = tmp_path / "build" / "app"  # repo clonado dentro de ~/build/
    (repo / "src").mkdir(parents=True)
    (repo / "dist").mkdir()
    (repo / "src" / "Home.tsx").write_text("export const H = () => <Text>Loading...</Text>;\n")
    (repo / "dist" / "bundle.js").write_text("x = <Text>Loading</Text>;\n")
    result = run(str(repo))
    assert result.returncode == 0, result.stderr
    assert "src/Home.tsx:1" in result.stdout and "dist/" not in result.stdout


def test_zero_files_scanned_is_an_error_not_clean(tmp_path):
    (tmp_path / "README.md").write_text("nada\n")
    result = run(str(tmp_path))
    assert result.returncode == 2
    assert "nenhum arquivo" in result.stderr and "0 pistas" not in result.stdout


def test_form_in_plain_scrollview_is_flagged_and_keyboard_aware_is_not(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Edit.tsx").write_text(
        "<ScrollView>\n  <TextInput value={bio} onChangeText={setBio} />\n</ScrollView>\n")
    (tmp_path / "src" / "Ok.tsx").write_text(
        "<KeyboardAwareScrollView bottomOffset={24}>\n  <TextInput value={v} />\n</KeyboardAwareScrollView>\n")
    result = run(str(tmp_path))
    assert "keyboard-covers-field" in result.stdout
    assert "src/Edit.tsx" in result.stdout and "src/Ok.tsx" not in result.stdout


def test_fake_input_and_plus_that_adds_blank_row(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Courses.tsx").write_text(
        '<TextInput\n  placeholder="Novo curso..."\n  editable={false}\n  style={s.input}\n/>\n'
        '<TouchableOpacity onPress={() => appendCourse({ value: "" })} />\n')
    (tmp_path / "src" / "Locked.tsx").write_text(
        '<TextInput value={email} editable={false} placeholder="E-mail" />\n')
    result = run(str(tmp_path))
    assert "fake-input" in result.stdout and "src/Locked.tsx" not in result.stdout
    assert "append-empty-row" in result.stdout and "src/Courses.tsx:6" in result.stdout


def test_initials_from_first_two_letters_flagged_word_by_word_is_not(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Avatar.tsx").write_text("const initials = name.slice(0, 2).toUpperCase();\n")
    (tmp_path / "src" / "Ok.tsx").write_text(
        'const initials = name.split(" ").map((p) => p[0]).join("").slice(0, 2).toUpperCase();\n')
    result = run(str(tmp_path))
    assert "initials-first-two-letters" in result.stdout
    assert "src/Avatar.tsx:1" in result.stdout and "src/Ok.tsx" not in result.stdout


def test_date_field_nullish_fallback_flagged_or_fallback_is_not(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Picker.tsx").write_text("<DateTimePicker value={value ?? new Date()} />\n")
    (tmp_path / "src" / "Ok.tsx").write_text(
        "<DateTimePicker value={value || new Date()} />\nconst d = createdAt ?? new Date();\n")
    result = run(str(tmp_path))
    assert "date-fallback-nullish" in result.stdout
    assert "src/Picker.tsx:1" in result.stdout and "src/Ok.tsx" not in result.stdout


def test_plural_after_nao_in_accessibility_label(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Bell.tsx").write_text("<Pressable accessibilityLabel={`${count} não lidas`} />\n")
    (tmp_path / "src" / "Ok.tsx").write_text(
        "<Pressable accessibilityLabel={`${count} ${count === 1 ? 'não lida' : 'não lidas'}`} />\n"
        "<Text>{`${data} às 10h`}</Text>\n")
    result = run(str(tmp_path))
    assert "plural-fixed" in result.stdout
    assert "src/Bell.tsx:1" in result.stdout and "src/Ok.tsx" not in result.stdout


def test_help_prints_usage_instead_of_reading_it_as_a_path():
    result = run("--help")
    assert result.returncode == 0
    assert "usage:" in result.stdout and "não encontrado" not in result.stderr


def test_raw_error_message_is_media_without_translating_client(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Pedido.tsx").write_text("onError: (err) => toast.error(err.message),\n")
    hits = json.loads(run(str(tmp_path), "--json").stdout)
    assert [(h["rule"], h["sev"]) for h in hits] == [("raw-error-message", "media")]


def test_raw_error_message_drops_to_baixa_when_api_client_translates_and_ignores_logs(tmp_path):
    (tmp_path / "src" / "api").mkdir(parents=True)
    (tmp_path / "src" / "hooks").mkdir()
    (tmp_path / "src" / "api" / "client.ts").write_text(
        'export class ApiError extends Error {}\n'
        'if (aborted) {\n  throw new ApiError(\n    0,\n    "Tempo de conexão esgotado. Verifique sua internet.",\n  );\n}\n')
    (tmp_path / "src" / "hooks" / "use-pedidos.ts").write_text("onError: (err: Error) => toast.error(err.message),\n")
    hits = json.loads(run(str(tmp_path), "--json").stdout)
    raw = [h for h in hits if h["rule"] == "raw-error-message"]
    assert [h["sev"] for h in raw] == ["baixa"] and "src/api/client.ts" in raw[0]["desc"]

    other = tmp_path / "semclient"
    (other / "src").mkdir(parents=True)
    (other / "src" / "Loja.tsx").write_text("Alert.alert('Erro', err.message); console.error(err.message)\n"
                                             "setError(e.message)\n")
    (other / "src" / "log.ts").write_text("console.error(err.message); logger.warn(e.message); Sentry.captureException(error)\n")
    sevs = [(h["file"], h["line"], h["sev"]) for h in json.loads(run(str(other), "--json").stdout) if h["rule"] == "raw-error-message"]
    assert sevs == [("src/Loja.tsx", 1, "media"), ("src/Loja.tsx", 2, "media")]  # log is not screen: no hit


def test_date_rules_cover_date_fns_and_portuguese_names():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "ugly_scan.py"
    spec = importlib.util.spec_from_file_location("ugly_scan_rules", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rules = {rule[0]: rule[-1] for rule in module.RULES}
    assert rules["ampm-or-us-date"].search('format(new Date(pedido.criadoEm), "MM/dd/yyyy hh:mm a")')
    assert not rules["ampm-or-us-date"].search('format(data, "dd/MM/yyyy HH:mm")')
    assert rules["date-fallback-nullish"].search("new Date(dataNascimento ?? new Date())")
    assert not rules["date-fallback-nullish"].search("total ?? new Date()")
