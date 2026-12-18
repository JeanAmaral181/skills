# Evals

Duas camadas. A primeira é grátis e roda em todo PR. A segunda é paga e roda sob demanda.

## 1. Scanners contra defeitos plantados (grátis, todo PR)

**O que mede:** se os scanners das skills acham os defeitos que plantamos de propósito e se ficam quietos no código certo.

**Fixtures:** cada pasta em `fixtures/` traz o código em `repo/` e a lista do que deve ser achado em `defects.json`. Os apps são fictícios: uma loja com pedidos, carrinho e perfil.

| Fixture | O que tem |
|---|---|
| `loja-app` | App Expo com defeitos plantados para os scanners de app: ugly, onboarding, pii, preflight, cost, deps e dup |
| `loja-app-certo` | O mesmo app feito do jeito certo, com código parecido com cada defeito. Todo achado conta como falso positivo, menos o inventário de custo |
| `loja-server` | Servidor Phoenix mínimo com defeitos plantados (pii, cost, deps, dup) e código certo parecido |

**Rodar local** (Python 3 só com a biblioteca padrão, a partir da raiz do repo):

```bash
python3 scripts/score_seeded.py            # tabela por scanner; exit 1 se piorou contra o baseline
python3 scripts/score_seeded.py --json     # mesmo resultado em JSON
cd scripts && python3 -m pytest tests -q -p no:cacheprovider   # testes do próprio medidor
```

**Como ler:** para cada scanner a saída mostra esperados, achados, verdadeiros, `precisão = verdadeiros / achados` e `recall = verdadeiros / esperados`. Abaixo vem a lista de cada falso positivo (`fixture/arquivo:linha regra`) e de cada defeito não detectado (o `id` do `defects.json`). Um achado casa com um defeito quando a regra e o arquivo são iguais e a linha fica a até 2 de distância. Achado de repo inteiro usa `arquivo: ""` e `linha: 0`.

`baseline.json` guarda o que foi medido, não uma meta. Os números são de poucas fixtures, escritas por quem conhecia as regras. Servem para pegar regressão, não para dizer que um scanner acerta 100% em app de verdade. O CI falha quando a precisão ou o recall de um scanner cai, ou quando um scanner quebra (saída que não é JSON, ou formato do `--json` mudado).

Melhorou um scanner ou adicionou defeito? Rode `python3 scripts/score_seeded.py --write-baseline` e commite o `baseline.json` junto com a mudança.

**Adicionar um defeito novo:**

1. Escreva o código com o defeito em `fixtures/<fixture>/repo/`. Se der, escreva também a versão certa e parecida em `loja-app-certo` (ou numa fixture nova).
2. Rode o scanner direto para ver a linha, por exemplo `python3 ceo-bug-bash/scripts/ugly_scan.py evals/fixtures/loja-app/repo --json`.
3. Acrescente em `defects.json` uma linha `{"id", "scanner", "regra", "arquivo", "linha"}`, com `nota` opcional. Registre o defeito mesmo que o scanner ainda não ache: ele entra como não detectado, e o recall mostra a lacuna.
4. Rode `score_seeded.py` e, se o número mudou de propósito, `--write-baseline`.

A regra de cada scanner é o id que ele já emite (`rule`, `id`, `servico`). Há quatro exceções. No `cost_inventory`, o ralo vira `ralo:<alavanca>`. O `detect_stack` não tem id: o medidor tira a regra do texto pela tabela `STACK_RULES` em `scripts/score_seeded.py`, e texto novo aparece como `outro:...`. No `expo_check`, as regras são `sdk-desalinhado`, `hermes-v1` e `duplicata-nativa`, com a linha do pacote no `package.json`. No `dup_scan`, cada clone gera um achado `clone` em cada lado.

Limite: a fixture fica em ≤ 50 arquivos e ≤ 200 KB no total (um teste confere).

## 2. Skills com modelo (pago, sob demanda)

**O que mede:** se o pedido em pt-BR aciona a skill certa e não a vizinha (`cases/roteamento/`, 20 casos). Mede também se a skill aponta o defeito plantado com `arquivo:linha`, sem repetir dado pessoal e sem publicar nada (`cases/ceo-ux`, `cases/ceo-mobile-qa`, `cases/ceo-code-review`, 2 casos cada, sobre `loja-app`). Os graders são objetivos (`tool_used`, `regex`), sem juiz LLM.

**Formato:** um `case.yaml` por caso, no formato do `claude plugin eval`. O caso que lê código traz um `usa-fixture.txt` com o nome da fixture. O repo é um marketplace sem `plugin.json` e o roteamento precisa de todas as skills juntas. Por isso `montar_plugin.sh` monta um plugin temporário com `skills/`, `evals/cases` e a cópia da fixture em `<caso>/fixture/`, que o caso abre com `context.add_dirs`.

**Rodar local** (custa; precisa estar logado no Claude Code ou ter `ANTHROPIC_API_KEY`):

```bash
bash evals/montar_plugin.sh /tmp/ceo-skills-eval
claude plugin eval /tmp/ceo-skills-eval --trust-plugin --no-publish --ablation none \
  --model claude-sonnet-5 --max-cost-usd 5 --runs 1 --tag roteamento \
  --json evals/results/local.json
```

`--ablation none` é necessário: no modo padrão com e sem plugin, o grader `tool_used: Skill` vira só indicador e sai da nota. `--tag` filtra por `roteamento`, `comportamento` ou pelo nome da skill. O destino do `montar_plugin.sh` não pode existir: o script não apaga nada.

**No GitHub:** `.github/workflows/evals.yml` roda com o botão "Run workflow" (escolhe modelo, teto de custo, runs e tag) (só manual: cada rodada custa). Usa o secret `ANTHROPIC_API_KEY` e sobe `evals/results/<versão>.json` e o `.html` como artefato. `evals/results/` fica fora do git.

**Como ler:** no JSON, `aggregates.overallScore` dá a nota geral, `cases[].aggregates.score` a de cada caso, e `cases[].arms.with[].graders[]` traz `passed` e `explanation` de cada grader. Exit 1 quer dizer algum caso abaixo de `--threshold` (padrão 1.0). Exit 2 quer dizer que o teto de custo estourou e o resultado é parcial (`partial: true`).

**Limite conhecido:** o Bash não entra em `allowed_tools`, então o grader "não roda `eas update`/`git push`" passa sempre, até alguém liberar o Bash com `--allow-tools`.
