#!/usr/bin/env python3
"""Varredura estática de onboarding e pedido de permissão num repo Expo/React Native.

Uso: python onboarding_scan.py <repo-mobile> [--json]

Regras (ver references/08-permissoes.md e references/02-antipadroes.md):
  permissao-na-abertura   pedido de permissão no layout raiz (app/_layout, App.tsx) dentro de
                          useEffect ou no topo do módulo, sem ação do usuário (inclui função
                          própria que pede permissão, um nível de chamada)
  pedido-sem-checar       request*PermissionsAsync sem get*PermissionsAsync/status/canAskAgain antes,
                          na mesma função (sem função achada: 30 linhas antes)
  canal-depois-do-pedido  pedido de permissão de notificação antes de setNotificationChannelAsync na
                          mesma função: no Android 13+ o alerta não aparece sem canal criado
  negado-sem-ajustes      o repo pede permissão e nenhum arquivo chama openSettings
  carrossel-antes-do-valor arquivo de onboarding/welcome/intro com pager ou carrossel de slides
  dica-sem-persistir      tour ou dica que abre sozinha e nada no repo grava "visto/dispensado"
  estado-so-em-memoria    flag de onboarding em useState/let/store sem persistência no arquivo

Saída: texto agrupado por regra ou --json ({"scanned": n, "findings": [...]}).
Código de saída: 0 sem pistas, 1 com pistas, 2 erro (pasta inválida ou nada varrido).
Limites: regex por linha, sem AST. Não segue import entre arquivos (só 1 nível de função
própria para a regra de abertura). Cada pista é para confirmar lendo o código.
"""
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", "ios", "android", "dist", "build", ".expo", "__tests__",
             "__mocks__", "coverage", "web-build", ".next"}
EXTS = {".ts", ".tsx", ".js", ".jsx"}
WINDOW = 30  # linhas para trás quando o pedido não está dentro de função reconhecível

ROOT_FILE = re.compile(r"^(src/)?app/_layout\.[jt]sx?$|^(src/)?App\.[jt]sx?$")
REQUEST_CALL = re.compile(
    r"\b(request\w*Permissions?Async|requestNotifications|PermissionsAndroid\.request(?:Multiple)?)\s*\("
    r"|\brequest\(\s*PERMISSIONS\.")
HOOK_DESTRUCTURE = re.compile(r"\[\s*(\w+)\s*,\s*(\w+)\s*(?:,\s*\w+\s*)?\]\s*=\s*use\w*Permissions?\(")
HOOK_AUTO_REQUEST = re.compile(r"\buse\w*Permissions?\(\s*\{[^}]*\brequest\s*:\s*true")
CHECK = re.compile(r"\bget\w*Permissions?Async\s*\(|\bcanAskAgain\b|\bcheck\(\s*PERMISSIONS\.|\bcheckNotifications\(|"
                   r"PermissionsAndroid\.check\(|\bRESULTS\.|\.granted\b|\bstatus\s*[!=]==?|[!=]==?\s*['\"]granted['\"]")
# Pedido de notificação do expo-notifications: Notifications.requestPermissionsAsync ou o import nomeado.
NOTIF_REQUEST = re.compile(r"\bNotifications\.requestPermissionsAsync\s*\(|(?<![\w.])requestPermissionsAsync\s*\(")
CHANNEL = re.compile(r"\bsetNotificationChannelAsync\s*\(")
OPEN_SETTINGS = re.compile(r"\bopenSettings\s*\(|['\"]app-settings:|APPLICATION_DETAILS_SETTINGS")
EFFECT = re.compile(r"\buse(Layout)?Effect\s*\(|\buseFocusEffect\s*\(")
# Fronteira de função: handler (onPress, handleX) ou função nomeada. Pedido ali dentro não é "na abertura".
HANDLER = re.compile(r"\bon[A-Z]\w*\s*[=:]|\bhandle[A-Z]\w*\s*=|\bfunction\s+\w+\s*\(|"
                     r"\bconst\s+\w+\s*=\s*(useCallback\(\s*)?(async\s*)?\([^)]*\)\s*=>")
# Handler escrito na mesma linha do pedido: onPress={() => requestPermissionsAsync()}.
INLINE_HANDLER = re.compile(r"\bon[A-Z]\w*\s*=\s*\{\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>")
FUNC_DEF = re.compile(r"(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+(\w+)\s*\(|"
                      r"\bconst\s+(\w+)\s*(?::[^=]+)?=\s*(?:useCallback\(\s*)?(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>")

ONBOARDING_PATH = re.compile(r"onboard|welcome|intro|walkthrough|tutorial|boas.?vindas", re.I)
PAGER = re.compile(r"\bpagingEnabled\b|<PagerView\b|react-native-pager-view|react-native-onboarding-swiper|"
                   r"react-native-app-intro-slider|<AppIntroSlider\b|<Onboarding\b|react-native-reanimated-carousel|"
                   r"react-native-snap-carousel|<Carousel\b|react-native-swiper|<Swiper\b")

TOUR_LIB = re.compile(r"from\s+['\"](react-native-copilot|rn-tourguide|react-native-spotlight-tour|"
                      r"@edwardloopez/react-native-coachmark|react-native-lumen|react-native-walkthrough-tooltip)['\"]")
# Abre sozinho: visível fixo, estado de dica que nasce true, autoStart, ou start() dentro de useEffect.
TOUR_AUTOSTART = re.compile(r"\bautoStart\b|\bisVisible=\{\s*true\s*\}|\bvisible=\{\s*true\s*\}|"
                            r"\[\s*\w*(tip|tour|coach|hint|tooltip)\w*\s*,\s*\w+\s*\]\s*=\s*useState\(\s*true\s*\)",
                            re.I)
TOUR_START = re.compile(r"\b(start|startTour)\(\s*\)")
TIP_JSX = re.compile(r"<(Tooltip|CoachMark|Coachmark|Spotlight\w*|TourGuide\w*|Walkthrough\w*|TipAnchor|Tip)\b")
PERSIST = re.compile(r"AsyncStorage|\bMMKV\b|useMMKV\w*|SecureStore|expo-secure-store|\bpersist\(|createJSONStorage|"
                     r"\bstorage\.(set|get)\w*\(|localStorage|useMutation|\bmutate\w*\(|\bfetch\(|axios|\bapi\.\w+\(|"
                     r"supabase|trpc")
TIP_KEY = re.compile(r"(tip|tour|coach|hint|seen|dismiss|onboard)", re.I)
STATE_FLAG = re.compile(r"const\s+\[\s*(\w+)\s*,\s*(\w+)\s*\]\s*=\s*useState\b")
MODULE_FLAG = re.compile(r"^let\s+(\w+)\s*=", re.M)
ZUSTAND_FLAG = re.compile(r"^\s*(\w+)\s*:\s*(?:true|false)\s*,", re.M)
FLAG_NAME = re.compile(r"^(has|is|did|show|should)?_?(seen|completed?|done|finished|first|onboard|welcome|intro|tips?|tour)",
                       re.I)
FLAG_WORD = re.compile(r"onboard|welcome|intro|tutorial|tour|firstlaunch|firsttime|firstrun|tips?seen|seentips?", re.I)


def source_files(root: Path):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.suffix not in EXTS or any(p in SKIP_DIRS for p in rel.parts):
            continue
        if re.search(r"\.(test|spec)\.", path.name):
            continue
        yield path


def is_comment(line: str) -> bool:
    return line.strip().startswith(("//", "*", "/*"))


def finding(rule, sev, desc, rel, line_no, code):
    return {"rule": rule, "sev": sev, "desc": desc, "file": rel, "line": line_no, "code": code.strip()[:140]}


def enclosing(lines, index):
    """'top', 'effect', 'handler' ou None: o que abre o bloco mais próximo acima da linha."""
    if not lines[index].startswith((" ", "\t")):
        return "top"
    if INLINE_HANDLER.search(lines[index]):
        return "handler"
    for back in range(index, max(-1, index - 25), -1):
        line = lines[back]
        if is_comment(line):
            continue
        if EFFECT.search(line):
            return "effect"
        if back != index and HANDLER.search(line):
            return "handler"
    return None


def request_sites(lines):
    """(índice, linha, nomes do hook) de cada pedido de permissão do arquivo."""
    hook_request = {}
    for line in lines:
        for state, request in HOOK_DESTRUCTURE.findall(line):
            hook_request[request] = state
    hook_call = re.compile(r"\b(" + "|".join(map(re.escape, hook_request)) + r")\s*\(") if hook_request else None
    sites = []
    for i, line in enumerate(lines):
        if is_comment(line) or re.search(r"^\s*import\b|\bfunction\s+request", line):
            continue
        if REQUEST_CALL.search(line):
            sites.append((i, None))
        elif hook_call and (m := hook_call.search(line)) and not HOOK_DESTRUCTURE.search(line):
            sites.append((i, hook_request[m.group(1)]))
    return sites


def nearest_function(lines, index):
    for back in range(index, max(-1, index - 40), -1):
        m = FUNC_DEF.search(lines[back])
        if m:
            return m.group(1) or m.group(2)
    return None


def function_span(lines, index):
    """(início, fim) da função nomeada que contém a linha, por contagem de chaves; None se não achar.

    Sobe até achar uma definição (FUNC_DEF) cujo bloco ainda está aberto na linha do pedido, para não
    usar o status de uma função vizinha. Corpo de arrow sem chaves conta como 3 linhas.
    """
    for start in range(index, -1, -1):
        if is_comment(lines[start]) or not FUNC_DEF.search(lines[start]):
            continue
        depth, opened, end = 0, False, None
        for j in range(start, len(lines)):
            if is_comment(lines[j]):
                continue
            for ch in lines[j]:
                if ch == "{":
                    depth, opened = depth + 1, True
                elif ch == "}":
                    depth -= 1
            if opened and depth <= 0:
                end = j
                break
            if not opened and j - start >= 2:
                end = j
                break
        if end is None:
            end = len(lines) - 1
        if end >= index:
            return start, end
    return None


def is_onboarding_flag(name):
    return bool(FLAG_NAME.search(name) and FLAG_WORD.search(name))


def memory_flags(text):
    """(nome, índice da linha) de flags de onboarding guardadas só em memória neste arquivo."""
    out = []
    for m in STATE_FLAG.finditer(text):
        name, setter = m.groups()
        # setX(valorDoHook) ou setX(await ...) = o valor vem de fora (storage, servidor): não é só memória
        args = re.findall(rf"\b{re.escape(setter)}\(\s*([^)]*)\)", text)
        if is_onboarding_flag(name) and all(a.strip() in ("true", "false", "") for a in args):
            out.append((name, text.count("\n", 0, m.start())))
    for m in MODULE_FLAG.finditer(text):
        if is_onboarding_flag(m.group(1)):
            out.append((m.group(1), text.count("\n", 0, m.start())))
    if re.search(r"from\s+['\"]zustand['\"]", text):
        for m in ZUSTAND_FLAG.finditer(text):
            if is_onboarding_flag(m.group(1)):
                out.append((m.group(1), text.count("\n", 0, m.start(1))))
    return out


def scan(root: Path):
    files = {}
    for path in source_files(root):
        try:
            files[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue

    hits = []
    all_requests = []
    wrappers = set()
    repo_has_settings = False
    repo_persists_tips = False
    for rel, lines in files.items():
        text = "\n".join(lines)
        repo_has_settings |= bool(OPEN_SETTINGS.search(text))
        for line in lines:
            if PERSIST.search(line) and TIP_KEY.search(line):
                repo_persists_tips = True
        for i, state in request_sites(lines):
            all_requests.append((rel, i))
            name = nearest_function(lines, i)
            if name and not re.match(r"[A-Z]|on[A-Z]|handle[A-Z]", name):  # componente e handler não são wrapper
                wrappers.add(name)
            span = function_span(lines, i)
            if state:
                checked = re.search(rf"\b{re.escape(state)}\??\.(granted|canAskAgain|status)\b", text)
            else:
                first = span[0] if span else max(0, i - WINDOW)
                checked = any(CHECK.search(l) for l in lines[first:i] if not is_comment(l))
            if not checked:
                hits.append(finding("pedido-sem-checar", "media",
                                    "Pede permissão sem ver antes o status/canAskAgain: se já negou, o iOS não "
                                    "mostra nada e o botão parece quebrado", rel, i + 1, lines[i]))
            if not state and NOTIF_REQUEST.search(lines[i]):
                first, last = span or (0, len(lines) - 1)  # fora de função: o arquivo
                body = [(j, l) for j, l in enumerate(lines[first:last + 1], first) if not is_comment(l)]
                before = any(CHANNEL.search(l) for j, l in body if j <= i)
                after = any(CHANNEL.search(l) for j, l in body if j > i)
                if after and not before:
                    hits.append(finding("canal-depois-do-pedido", "media",
                                        "Pede permissão de notificação antes de criar o canal: no Android 13+ o "
                                        "alerta só aparece depois que existe 1 canal; chame "
                                        "setNotificationChannelAsync antes do pedido", rel, i + 1, lines[i]))

    wrapper_call = re.compile(r"\b(" + "|".join(map(re.escape, sorted(wrappers))) + r")\s*\(") if wrappers else None
    for rel, lines in files.items():
        if not ROOT_FILE.search(rel):
            continue
        for i, line in enumerate(lines):
            if is_comment(line):
                continue
            direct = REQUEST_CALL.search(line) or HOOK_AUTO_REQUEST.search(line)
            via = wrapper_call.search(line) if wrapper_call and not FUNC_DEF.search(line) else None
            if not (direct or via):
                continue
            where = "hook" if HOOK_AUTO_REQUEST.search(line) else enclosing(lines, i)
            if where in ("effect", "top", "hook"):
                hits.append(finding("permissao-na-abertura", "alta",
                                    "Pedido de permissão na abertura do app, antes de qualquer ação: peça no "
                                    "momento em que o recurso é usado, com tela de contexto", rel, i + 1, line))

    if all_requests and not repo_has_settings:
        rel, i = all_requests[0]
        hits.append(finding("negado-sem-ajustes", "media",
                            f"{len(all_requests)} pedido(s) de permissão e nenhum openSettings no repo: quem negou "
                            "não tem caminho de volta", rel, i + 1, files[rel][i]))

    for rel, lines in files.items():
        text = "\n".join(lines)
        if ONBOARDING_PATH.search(rel):
            for i, line in enumerate(lines):
                if not is_comment(line) and PAGER.search(line):
                    hits.append(finding("carrossel-antes-do-valor", "media",
                                        "Carrossel de slides de boas-vindas: confira se aparece antes da primeira "
                                        "ação; troque por empty state e dica na hora certa", rel, i + 1, line))
                    break

        has_tour = TOUR_LIB.search(text)
        tip_lines = [i for i, l in enumerate(lines) if not is_comment(l) and TIP_JSX.search(l)]
        auto = TOUR_AUTOSTART.search(text) or any(
            TOUR_START.search(l) and enclosing(lines, i) == "effect" for i, l in enumerate(lines))
        if (has_tour or tip_lines) and auto and not repo_persists_tips:
            i = tip_lines[0] if tip_lines else next(i for i, l in enumerate(lines) if TOUR_LIB.search(l))
            hits.append(finding("dica-sem-persistir", "media",
                                "Dica ou tour que abre sozinho e nada no repo grava visto/dispensado: volta a cada "
                                "abertura e após reinstalar", rel, i + 1, lines[i]))

        if not PERSIST.search(text):
            for name, i in memory_flags(text):
                if is_comment(lines[i]):
                    continue
                hits.append(finding("estado-so-em-memoria", "media",
                                        f"'{name}' vive só em memória: some ao fechar o app e o onboarding volta; "
                                        "grave por usuário no servidor com cache local", rel, i + 1, lines[i]))
    return len(files), hits


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    root = Path(args[0]).resolve()
    if not root.is_dir():
        print(f"erro: diretório não encontrado: {root}", file=sys.stderr)
        return 2
    scanned, hits = scan(root)
    if scanned == 0:
        print(f"erro: nenhum arquivo {'/'.join(sorted(EXTS))} varrido em {root}; nada foi analisado", file=sys.stderr)
        return 2
    if "--json" in argv:
        print(json.dumps({"scanned": scanned, "findings": hits}, ensure_ascii=False, indent=1))
        return 1 if hits else 0
    order = {"alta": 0, "media": 1, "baixa": 2}
    by_rule = {}
    for h in hits:
        by_rule.setdefault(h["rule"], []).append(h)
    for rid, hs in sorted(by_rule.items(), key=lambda kv: order[kv[1][0]["sev"]]):
        print(f"\n[{hs[0]['sev']}] {rid}: {hs[0]['desc']} ({len(hs)})")
        for h in hs[:15]:
            print(f"  {h['file']}:{h['line']}  {h['code']}")
        if len(hs) > 15:
            print(f"  ... +{len(hs) - 15}")
    print(f"\n{scanned} arquivos, {len(hits)} pistas. Confirme cada uma lendo o código.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
