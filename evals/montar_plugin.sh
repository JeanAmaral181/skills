#!/usr/bin/env bash
# Monta um plugin temporário com todas as skills do repo (pastas com SKILL.md) e os casos de evals/cases, no formato
# que `claude plugin eval` carrega (.claude-plugin/plugin.json + skills/ + evals/).
# Por que: o repo é um marketplace sem plugin.json, e o roteamento só se mede com todas as
# skills carregadas juntas. Caso com arquivo usa-fixture.txt recebe uma cópia de
# evals/fixtures/<nome>/repo em <caso>/fixture/ (o case.yaml expõe com context.add_dirs).
# Uso: bash evals/montar_plugin.sh <destino-que-ainda-não-existe>
set -euo pipefail

dest="${1:?uso: montar_plugin.sh <destino-que-ainda-não-existe>}"
root="$(cd "$(dirname "$0")/.." && pwd)"
if [ -e "$dest" ]; then
  echo "erro: $dest já existe; escolha uma pasta nova (nada foi apagado)" >&2
  exit 2
fi

mkdir -p "$dest/.claude-plugin" "$dest/skills" "$dest/evals"
dest="$(cd "$dest" && pwd)"  # absoluto: a cópia abaixo roda de dentro de cada skill
cat > "$dest/.claude-plugin/plugin.json" <<'JSON'
{
  "name": "ceo-skills-eval",
  "version": "0.0.0",
  "description": "Todas as skills do repo juntas, só para rodar evals/cases com claude plugin eval."
}
JSON
for manifest in "$root"/*/SKILL.md; do
  skill="$(dirname "$manifest")"
  name="$(basename "$skill")"
  mkdir -p "$dest/skills/$name"
  # tests/ e __pycache__ não fazem parte da skill que o modelo usa
  (cd "$skill" && find . -type f ! -path '*/tests/*' ! -path '*/__pycache__/*' -print0 \
    | xargs -0 -I{} sh -c 'mkdir -p "$0/$(dirname "$1")" && cp "$1" "$0/$1"' "$dest/skills/$name" {})
done
cp -R "$root/evals/cases" "$dest/evals/cases"
find "$dest/evals/cases" -name usa-fixture.txt -type f | while read -r marker; do
  fixture="$(tr -d '[:space:]' < "$marker")"
  src="$root/evals/fixtures/$fixture/repo"
  [ -d "$src" ] || { echo "erro: $marker aponta para fixture inexistente: $fixture" >&2; exit 2; }
  cp -R "$src" "$(dirname "$marker")/fixture"
  rm "$marker"
done
echo "$dest"
