#!/usr/bin/env python3
"""Varredura estática de defeitos que o cliente vê num app RN/Expo em pt-BR.

Uso: python ugly_scan.py <repo-mobile> [--json]

Cada regra nasceu de um bug real (ver references/06-aprendizados-exemplo.md). Saída é
pista, não veredito: confirme lendo o código e, se possível, no print.
`raw-error-message` só olha o que vai para a tela (setError, toast.error, Alert.alert): log
(console, logger, Sentry) não é pista. Cai para baixa quando o client da API do app (pasta api/, http/, services/ ou arquivo *client*) já lança erro próprio com
mensagem em pt-BR: aí `err.message` costuma chegar traduzido e o que sobra conferir são os erros
que não passam pelo client.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", "ios", "android", "dist", "build", ".expo", "__tests__", "coverage"}
EXTS = {".ts", ".tsx", ".js", ".jsx"}

# Palavras terminadas em "s" que não são plural de substantivo ("${data} às 10h").
PLURAL_STOPWORDS = ("às", "as", "os", "das", "dos", "nas", "nos", "pelas", "pelos", "mais", "menos",
                    "após", "depois", "apenas", "antes", "atrás", "através", "vs", "is", "was", "has")

# (id, severidade, descrição, regex)
RULES = [
    ("money-tofixed", "alta", "Dinheiro com toFixed: sai 'R$ 1800.00' ou sem milhar",
     re.compile(r"R\$\s*\$?\{?[^\n]*toFixed\(|toFixed\(2\)\.replace\(")),
    ("http-code-in-text", "alta", "Código HTTP no texto mostrado ao usuário",
     re.compile(r"[`\"'][^`\"'\n]*\(\$\{[^}]*status[^}]*\}\)[^`\"'\n]*[`\"']")),
    ("raw-error-message", "media", "Mensagem crua de erro na tela (confira se é traduzida antes)",
     re.compile(r"(setError|toast\.error|Alert\.alert)\([^)\n]*\b(e|err|error)\??\.message")),
    ("english-ui", "alta", "Texto em inglês visível",
     re.compile(r">\s*(Loading|Error|Cancel|Submit|Save|Delete|Retry|Something went wrong|No data)\.{0,3}\s*<|"
                r"(title|label|placeholder|message|text)\s*[:=]\s*[\"'](Loading|Error|Cancel|Submit|Save|Delete|Retry)[\"']")),
    ("plural-fixed", "baixa", "Plural fixo com número em template ('1 itens', '1 dias')",
     # "não" opcional: "1 não lidas" num accessibilityLabel só aparece no VoiceOver
     re.compile(r"`[^`\n]*\$\{[^}]+\}\s+(?:não\s+)?(?!(?:" + "|".join(PLURAL_STOPWORDS) + r")\b)[a-zà-ú]{2,}s\b")),
    ("missing-accent", "baixa", "Palavra sem acento em texto visível",
     re.compile(r"[\"'`>][^\"'`<\n]*\b(Nao|nao|possivel|Voce|voce|sessao|Sessao|Endereco|endereco|ate|tambem|numero|Numero|codigo|Codigo|horario|Horario|proxima|Proxima|historico|Historico|configuracoes|Configuracoes|informacoes)\b[^\"'`<\n]*[\"'`<]")),
    ("raw-null-ui", "alta", "undefined/null/NaN/Invalid date podem vazar em template",
     re.compile(r"[\"'`](undefined|null|NaN|Invalid date)[\"'`]|\?\?\s*[\"']undefined")),
    ("ampm-or-us-date", "media", "Formato de data americano ou AM/PM",
     # moment usa format("MM/DD"); date-fns usa format(data, "MM/dd ... a")
     re.compile(r"format\((?:[^\"'()]*(?:\([^()]*\))?[^\"'()]*,\s*)?[\"'][^\"']*(MM/DD|MM/dd|hh:mm\s*[aA]\b|h:mm\s*[aA]\b)[^\"']*[\"']")),
    ("decimal-point-unit", "baixa", "Número com ponto antes de unidade ('1.2km')",
     re.compile(r"toFixed\(1\)\}\s*(km|kg|m)\b")),
    ("append-empty-row", "media", "'+' que cria linha vazia em vez de adicionar o que foi digitado",
     re.compile(r"\bappend\w*\(\s*\{\s*\w+:\s*[\"']{2}\s*\}\s*\)")),
    ("initials-first-two-letters", "baixa",
     "Iniciais com as 2 primeiras letras do nome ('JO' em vez de 'JS'): use primeiro e último nome",
     re.compile(r"\.(slice|substring)\(0,\s*2\)\.toUpperCase\(\)")),
    ("date-fallback-nullish", "media",
     "Fallback com ?? em campo de data: '' não é nullish, o seletor abre em data inválida e grava a hora do relógio",
     re.compile(r"\b(value|\w*[dD]ate|\w*[tT]ime|[dD]ata\w*|\w*[dD]ata|[hH]ora\w*|\w*[hH]ora)\s*\?\?\s*new Date\(\)")),
    ("case-sensitive-error-map", "media", "Mapa de erro do servidor com chave em inglês: compare sem maiúsculas",
     re.compile(r"[\"'](Not found|Internal server error|Unauthorized|Bad request)[\"']\s*:")),
]


# Regras que olham o arquivo inteiro: o defeito nasce da combinação de props.
FILE_RULES = [
    ("sheet-auto-scrollable", "media",
     "TrueSheet com detents auto e scrollable: no iOS abre na altura máxima com vazio embaixo",
     lambda text: re.search(r"detents=\{\[\s*[\"']auto[\"']\s*\]\}", text) and re.search(r"^\s*scrollable\b", text, re.M)),
    ("sheet-footer-transparent", "media",
     "TrueSheet com footer: confira com teclado aberto se o rodapé tem fundo e não cobre campos",
     lambda text: "<TrueSheet" in text and re.search(r"\bfooter=\{", text) and "TextInput" in text or ("<TrueSheet" in text and re.search(r"\bfooter=\{", text) and "<Input" in text)),
    ("keyboard-covers-field", "media",
     "ScrollView com campo e sem tratar o teclado: no iPhone pequeno o teclado cobre o campo de baixo e o Salvar",
     lambda text: keyboard_can_cover_field(text)),
    ("fake-input", "alta",
     "Campo que não aceita toque (editable={false} com placeholder e sem value): parece input e não digita",
     lambda text: has_fake_input(text)),
]


KEYBOARD_HANDLING = re.compile(
    r"KeyboardAwareScrollView|KeyboardAvoidingView|automaticallyAdjustKeyboardInsets|BottomSheetScrollView|<TrueSheet")
TEXT_FIELD = re.compile(r"<(TextInput|Input|PhoneInput|CurrencyInput)\b")
TEXT_INPUT_TAG = re.compile(r"<TextInput\b(?:(?!/>).)*?/>", re.S)


def keyboard_can_cover_field(text):
    """ScrollView comum com campo de texto e nada tratando o teclado no arquivo."""
    return bool(re.search(r"<ScrollView\b", text) and TEXT_FIELD.search(text) and not KEYBOARD_HANDLING.search(text))


def has_fake_input(text):
    """TextInput travado, com placeholder e sem valor: parece campo e não aceita toque."""
    return any("editable={false}" in tag and "placeholder" in tag and not re.search(r"\bvalue=", tag)
               for tag in TEXT_INPUT_TAG.findall(text))


API_CLIENT_PATH = re.compile(r"(^|/)(api|http|services?)/|client\.[jt]sx?$", re.I)
# throw new ApiError(0, "Tempo de conexão esgotado...") : erro próprio com texto em português
TRANSLATED_THROW = re.compile(r"throw\s+new\s+\w*Error\([^;]{0,200}?[\"'`][^\"'`\n]*[à-úÀ-Ú][^\"'`\n]*[\"'`]", re.S)


def translating_api_client(root: Path, files) -> str:
    """Caminho do client da API que já lança erro com mensagem em pt-BR, ou ''."""
    for path in files:
        rel = path.relative_to(root).as_posix()
        if API_CLIENT_PATH.search(rel):
            try:
                if TRANSLATED_THROW.search(path.read_text(encoding="utf-8")):
                    return rel
            except (UnicodeDecodeError, OSError):
                continue
    return ""


def source_files(root: Path):
    for path in root.rglob("*"):
        # só o caminho relativo: um repo dentro de ~/build/ não pode sumir inteiro
        if path.suffix not in EXTS or any(p in SKIP_DIRS for p in path.relative_to(root).parts):
            continue
        if ".test." in path.name:
            continue
        yield path


def scan(root: Path):
    hits = []
    client = translating_api_client(root, sorted(source_files(root)))
    for path in source_files(root):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        text = "\n".join(lines)
        for rid, sev, desc, check in FILE_RULES:
            if check(text):
                hits.append({"rule": rid, "sev": sev, "desc": desc,
                             "file": str(path.relative_to(root)), "line": 1, "code": "(arquivo)"})
        for n, line in enumerate(lines, 1):
            s = line.strip()
            if s.startswith(("//", "*", "/*")):
                continue
            for rid, sev, desc, rx in RULES:
                if rid == "plural-fixed" and re.search(r"(===|==|>|<)\s*1\b|plural", line):
                    continue
                # split/join na linha: já monta as iniciais palavra por palavra
                if rid == "initials-first-two-letters" and re.search(r"\b(split|join)\(", line):
                    continue
                if rx.search(line):
                    hit_sev, hit_desc = sev, desc
                    if rid == "raw-error-message" and client:
                        hit_sev, hit_desc = "baixa", desc + f" [o client {client} já traduz: confira só erros fora dele]"
                    hits.append({"rule": rid, "sev": hit_sev, "desc": hit_desc,
                                 "file": str(path.relative_to(root)), "line": n, "code": s[:140]})
    return hits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", help="pasta do app mobile")
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    args = parser.parse_args(argv)
    root = Path(args.repo).resolve()
    if not root.is_dir():
        print(f"erro: diretório não encontrado: {root}", file=sys.stderr)
        sys.exit(2)
    if next(source_files(root), None) is None:
        print(f"erro: nenhum arquivo {'/'.join(sorted(EXTS))} varrido em {root}; nada foi analisado", file=sys.stderr)
        sys.exit(2)
    hits = scan(root)
    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=1))
        return
    order = {"alta": 0, "media": 1, "baixa": 2}
    by_rule = {}
    for h in hits:  # mesma regra com severidades diferentes vira dois grupos
        by_rule.setdefault((h["rule"], h["sev"]), []).append(h)
    for (rid, _), hs in sorted(by_rule.items(), key=lambda kv: order[kv[0][1]]):
        print(f"\n[{hs[0]['sev']}] {rid}: {hs[0]['desc']} ({len(hs)})")
        for h in hs[:15]:
            print(f"  {h['file']}:{h['line']}  {h['code']}")
        if len(hs) > 15:
            print(f"  ... +{len(hs) - 15}")
    print(f"\n{len(hits)} pistas. Confirme cada uma antes de chamar de bug.")


if __name__ == "__main__":
    main()
