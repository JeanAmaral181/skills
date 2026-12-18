import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)

import contrast  # noqa: E402
import lint_report  # noqa: E402
import map_routes  # noqa: E402
import oklch  # noqa: E402
import search  # noqa: E402

EXPO_APP = {
    "app/_layout.tsx": "export default function RootLayout() { return null }",
    "app/(tabs)/_layout.tsx": "export default function TabsLayout() { return null }",
    "app/(tabs)/index.tsx": "export default function Home() { return null }",
    "app/(tabs)/__tests__/home.test.tsx": 'test("x", () => {})',
    "app/lesson/[id].tsx": "export default function Lesson() { return null }",
    "app/lesson/lesson.spec.tsx": 'test("y", () => {})',
    "app/profile/index.tsx": "export { default } from '@/screens/lesson-screen';",
    "src/screens/lesson-screen.tsx": "export default function LessonScreen() { return null }",
}
RN_NAV = {
    "src/Navigation.tsx": """const Stack = createNativeStackNavigator()
const Tab = createBottomTabNavigator()
export function Root() {
  return (
    <Tab.Navigator>
      <Tab.Screen name="Home" component={HomeScreen} />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
      />
    </Tab.Navigator>
  )
}
const Auth = createNativeStackNavigatorWithAuth()
export function Lazy() {
  return <Auth.Screen name="Moderation" getComponent={() => ModerationScreen} />
}
const HomeTab = createNativeStackNavigatorWithAuth<HomeTabParams>()
""",
}


def build_tree(root, files):
    """Fixtures are written at test time: route names like (tabs) and [id] are not valid in a .skill zip."""
    for rel, content in files.items():
        path = os.path.join(str(root), *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content + "\n")
    return str(root)


def test_contrast_black_on_white_is_21():
    assert round(contrast.contrast_ratio("#000000", "#FFFFFF"), 2) == 21.0


def test_contrast_short_hex_and_aa_threshold():
    ratio = contrast.contrast_ratio("#777", "#fff")
    assert 4.4 < ratio < 4.5
    assert contrast.verdict(ratio, large_text=False)["AA"] is False
    assert contrast.verdict(ratio, large_text=True)["AA"] is True


def test_lint_flags_em_dash_jargon_vague_and_unsourced_number():
    text = "Tela robusta — ok\nPrecisa melhorar a acessibilidade\nConversao caiu 30%\n"
    rules = {rule for _, rule, _ in lint_report.lint(text, max_words=600)}
    assert {"em-dash", "jargon", "vague-fix", "unsourced-number"} <= rules


def test_lint_accepts_tagged_number_and_finding_with_evidence():
    text = (
        "Contraste do botao 3.1:1 [medido]\n"
        "- **P1** Botao sem estado de loading `app/(tabs)/index.tsx:42`\n"
    )
    assert lint_report.lint(text, max_words=600) == []


def test_lint_flags_finding_without_evidence_and_ignores_code_blocks():
    text = "- **P0** Fluxo confuso\n```\nrobust — 30%\n```\n"
    rules = [rule for _, rule, _ in lint_report.lint(text, max_words=600)]
    assert rules == ["no-evidence"]


def test_lint_word_budget():
    rules = [rule for _, rule, _ in lint_report.lint("palavra " * 50, max_words=10)]
    assert rules == ["too-long"]


def test_map_routes_expo_router(tmp_path):
    screen_map = map_routes.build_map(build_tree(tmp_path, EXPO_APP))
    screens = {r["route"] for r in screen_map["expo-router"] if r["kind"] == "screen"}
    assert screens == {"/", "/lesson/[id]", "/profile"}
    assert "expo-router" in screen_map["detected"]
    profile = next(r for r in screen_map["expo-router"] if r["route"] == "/profile")
    assert profile["target"] == os.path.join("src", "screens", "lesson-screen.tsx")


def test_map_routes_react_navigation(tmp_path):
    screen_map = map_routes.build_map(build_tree(tmp_path, RN_NAV))
    names = {(s["name"], s["component"]) for s in screen_map["react-navigation"]}
    assert names == {("Home", "HomeScreen"), ("Profile", "ProfileScreen"), ("Moderation", "ModerationScreen")}
    assert {n["type"] for n in screen_map["navigators"]} == {"NativeStack", "BottomTab"}
    assert len(screen_map["navigators"]) == 4


def test_map_routes_cli_exit_code_when_nothing_found(tmp_path):
    result = subprocess.run([sys.executable, os.path.join(SCRIPTS, "map_routes.py"), str(tmp_path)])
    assert result.returncode == 2


def test_search_ranks_matching_row_first(tmp_path):
    (tmp_path / "components.csv").write_text(
        "pattern,when\nBottom sheet,interacao curta com botao fechar\nTab bar,navegacao principal visivel\n",
        encoding="utf-8",
    )
    rows = search.load_rows(str(tmp_path), ["components"])
    results = search.rank("sheet fechar", rows, limit=5)
    assert results[0][2]["pattern"] == "Bottom sheet"
    assert len(results) == 1


def test_search_normalizes_accents(tmp_path):
    (tmp_path / "heuristics.csv").write_text("name\nNavegação visível\n", encoding="utf-8")
    results = search.rank("navegacao", search.load_rows(str(tmp_path), ["heuristics"]), limit=5)
    assert len(results) == 1


def test_data_csvs_are_well_formed_and_sourced():
    data_dir = os.path.join(SCRIPTS, "..", "data")
    for domain in search.DOMAINS:
        rows = search.load_rows(data_dir, [domain])
        assert rows, f"{domain}.csv missing or empty"
        ids = [row["id"] for _, row in rows]
        assert len(ids) == len(set(ids)), f"duplicate id in {domain}.csv"
        for _, row in rows:
            assert None not in row and all(v != "" for v in row.values()), f"bad row in {domain}: {row}"
            if "source" in row:
                assert row["source"].startswith("https://"), f"unsourced row {row['id']}"


def test_every_file_cited_in_skill_md_exists():
    import re as _re
    skill_root = os.path.join(SCRIPTS, "..")
    skill_md = open(os.path.join(skill_root, "SKILL.md"), encoding="utf-8").read()
    cited = set(_re.findall(r"`((?:references|agents|assets|scripts|data)/[\w./-]+)`", skill_md))
    assert cited, "SKILL.md cites no bundled file"
    missing = [path for path in cited if not os.path.exists(os.path.join(skill_root, path))]
    assert missing == []


def test_short_reference_names_in_skill_md_resolve():
    import re as _re
    skill_root = os.path.join(SCRIPTS, "..")
    skill_md = open(os.path.join(skill_root, "SKILL.md"), encoding="utf-8").read()
    names = {f for f in os.listdir(os.path.join(skill_root, "references"))}
    for short in set(_re.findall(r"`(\d\d-[\w-]+\.md)`", skill_md)):
        assert short in names, short
    for number in set(_re.findall(r"`(\d\d)`", skill_md)):
        assert any(n.startswith(number + "-") for n in names), number


def test_report_template_example_passes_lint():
    example = (
        "# App de loja: análise UI/UX\n"
        "**Veredito:** checkout funciona. Maior alavanca: salvar endereço.\n"
        "| P | Problema e onde | Correção | Como conferir |\n|---|---|---|---|\n"
        "| P0 | Endereço não persiste `src/features/checkout/useAddress.ts:41` (H05) | salvar no envio | reabrir o app |\n"
        "| P1 | Botão Pagar com 3.1:1 [medido] [tela: Checkout] (SC37) | token de texto primário | contrast.py |\n"
    )
    assert lint_report.lint(example, max_words=600) == []


def test_lint_reads_stdin_so_no_file_is_needed():
    result = subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "lint_report.py"), "-"],
        input="Relatorio curto sem problemas\n", capture_output=True, text=True,
    )
    assert result.returncode == 0 and "clean" in result.stdout


def test_search_finds_tab_icon_pulse_motion_pattern():
    hits = search.rank("ícone de aba pulsar", search.load_rows(search.DATA_DIR, ["motion-patterns"]), 3)
    assert hits and hits[0][2]["id"] in {"MO02", "MO01", "MO41"}


def test_motion_patterns_rows_have_sources_and_platform():
    import csv
    rows = list(csv.DictReader(open(os.path.join(os.path.dirname(SCRIPTS), "data", "motion-patterns.csv"), encoding="utf-8")))
    assert len(rows) >= 45
    assert all(r["source"].startswith("http") and r["platform"] for r in rows)


# ---------- nav_audit ----------

def test_nav_audit_flags_nested_tabs_repeated_labels_and_disguised_filters():
    import nav_audit
    outline = {
        "title": "Financeiro - Auditoria",
        "levels": [
            ["Faturamento do mês", "Vínculos", "Resumão"],
            ["Faturamento do mês", "Liberados 0", "Inadimplentes 137", "Cancelados 109"],
            ["Todos 751", "Sem diferença 289", "Com diferença 462"],
        ],
        "heading": "Setembro de 2026",
        "columns": {"Motivo": ["Posse sem cobrança", "Posse sem cobrança", "Posse sem cobrança"]},
    }
    findings = nav_audit.audit(outline)
    rules = {f["rule"] for f in findings}
    assert "abas-dentro-de-abas" in rules          # 2 tab rows (level 3 is a partition -> filter, still 2 tab rows)
    assert "rotulo-repetido" in rules              # "Faturamento do mês" twice
    assert "filtro-como-aba" in rules              # 289 + 462 == 751
    assert "aba-vazia" in rules                    # Liberados 0
    assert "coluna-constante" in rules             # Motivo identical
    repeated = next(f for f in findings if f["rule"] == "rotulo-repetido")
    assert "Faturamento do mês" in repeated["detail"]


def test_nav_audit_is_quiet_on_a_clean_screen():
    import nav_audit
    outline = {
        "title": "Auditoria de setembro",
        "levels": [["Clientes 751", "Vínculos", "Resumo"]],
        "filters": ["Todos 751", "Sem diferença 289", "Com diferença 462"],
        "columns": {"Motivo": ["Posse sem cobrança", "Sem posse", "Cancelado"]},
    }
    assert nav_audit.audit(outline) == []


def test_nav_audit_reads_plain_text_outline():
    import nav_audit
    text = "title: Financeiro\nL1: A | B\nL2: A | C 0\nheading: Setembro\n"
    outline = nav_audit.parse_text(text)
    assert outline["levels"] == [["A", "B"], ["A", "C 0"]]
    rules = {f["rule"] for f in nav_audit.audit(outline)}
    assert {"abas-dentro-de-abas", "rotulo-repetido", "aba-vazia"} <= rules


def test_screen_checks_have_sources_and_cover_core_types():
    import csv
    rows = list(csv.DictReader(open(os.path.join(os.path.dirname(SCRIPTS), "data", "screen-checks.csv"), encoding="utf-8")))
    assert len(rows) >= 30
    assert all(r["source"].startswith("http") for r in rows)
    assert {"formulario", "tabela", "dashboard", "vazio", "modal", "lista", "busca", "navegacao", "feedback"} <= {r["screen_type"] for r in rows}


def test_oklch_known_value_and_round_trip():
    big_l, chroma, hue = oklch.hex_to_oklch("#FF0000")
    assert abs(big_l - 0.628) < 0.002 and abs(chroma - 0.2577) < 0.002 and abs(hue - 29.23) < 0.1
    for color in ("#E8792B", "#14161A", "#808080", "#FFFFFF"):
        assert oklch.oklch_to_hex(*oklch.hex_to_oklch(color)) == color


def test_oklch_ramp_and_gradient_stay_in_gamut():
    tints = oklch.ramp("#E8792B", 9)
    assert len(tints) == 9 and tints[0] != tints[-1]
    lightness = [oklch.hex_to_oklch(c)[0] for c in tints]
    assert lightness == sorted(lightness, reverse=True)
    stops = oklch.gradient("#0000FF", "#FFFF00", 5)
    assert stops[0] == "#0000FF" and stops[-1] == "#FFFF00"
    assert all(len(c) == 7 and c.startswith("#") for c in stops)


# ---------- audit fixes: table evidence, narration, PT stems, layout dedup ----------

def test_lint_requires_evidence_in_finding_table_rows():
    text = (
        "| P | Problema | Correção |\n|---|---|---|\n"
        "| P0 | Fluxo confuso | Juntar passos |\n"
        "| **P1** | Botão sem loading | Spinner no botão `src/checkout.tsx:12` |\n"
    )
    flagged = [(line, rule) for line, rule, _ in lint_report.lint(text, max_words=600)]
    assert flagged == [(3, "no-evidence")]


def test_lint_flags_process_narration():
    text = "Analisei o app inteiro.\nAgora vou propor\n- Li 12 arquivos\nAnalisando a tela de pedidos\nVerifiquei no simulador iOS; Android não verificado\nVoucher aparece duas vezes [tela: Carrinho]\n"
    flagged = [line for line, rule, _ in lint_report.lint(text, max_words=600) if rule == "narration"]
    assert flagged == [1, 2, 3, 4]


def test_search_folds_pt_gender_and_plural():
    assert search.stem("vazia") == search.stem("vazio") == search.stem("vazios")
    assert search.stem("botões") != "botões" and search.stem("botoes") == search.stem("botao")
    hits = search.rank("tela vazia", search.load_rows(search.DATA_DIR, ["screen-checks"]), 1)
    assert hits[0][2]["id"] == "SC16"


def test_map_routes_skips_layout_screen_options_already_mapped_as_routes(tmp_path):
    files = dict(EXPO_APP)
    files["app/_layout.tsx"] = (
        "export default function RootLayout() {\n"
        "  return <Stack><Stack.Screen name=\"lesson/[id]\" options={{}} />"
        "<Stack.Screen name=\"legacy\" component={LegacyScreen} /></Stack>\n}"
    )
    screen_map = map_routes.build_map(build_tree(tmp_path, files))
    assert [s["name"] for s in screen_map["react-navigation"]] == ["legacy"]
    assert screen_map["layout-screen-options-skipped"] == 1
    assert "1 <X.Screen> in _layout omitted" in map_routes.render_text(screen_map)
