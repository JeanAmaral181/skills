# CEO skills

[![CI](https://github.com/jeanamaralsilva/skills/actions/workflows/ci.yml/badge.svg)](https://github.com/jeanamaralsilva/skills/actions/workflows/ci.yml)
[![skills.sh](https://img.shields.io/badge/skills.sh-jeanamaralsilva%2Fskills-black)](https://skills.sh/jeanamaralsilva/skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

```bash
npx skills add jeanamaralsilva/skills
```

> **English:** eleven agent skills (Claude Code, Cursor, Codex, Gemini CLI, Copilot and any agent that reads `SKILL.md`) that look after a mobile app and its server the way a technical owner would: UX review, dependency audit, senior code review, mobile QA, bug bash, in-app onboarding, shipping to the App Store and Google Play, plain-language status briefs, production incidents, privacy and data protection (LGPD/GDPR), and running costs. Every data row cites its source. The skills are written in Brazilian Portuguese; agents follow them fine in any language and reply in yours.

Onze skills para o Claude (Cowork, Claude Code e qualquer agente que leia `SKILL.md`) que cuidam de um app mobile com servidor como um dono técnico cuidaria: UX, dependências, código, testes, ajuda de primeira vez, lançamento nas lojas, status em linguagem de negócio, incidente de produção, privacidade e custo. Cada uma reporta curto, no tom de quem responde ao CEO: o que está bom, o que quebrou, o que já foi resolvido e o que só o dono decide. Sem narrar processo, sem inventar resultado, sem esconder erro ou risco de segurança.

Nenhuma skill depende de um projeto específico. O que varia por projeto (repos, read-only, limites da máquina, design system, papéis de teste, credenciais por variável de ambiente) vai em `.ceo/config.md` na raiz do repo. Modelo completo em `ceo/assets/ceo-config.example.md`.

| Skill | Pergunta que responde | Tamanho |
|---|---|---|
| [ceo-ux](ceo-ux/) | O app está bom de usar? O que propor? Como fica a animação no iOS e no Android? | 21 guias mais 10 no pacote visual (motion, tipografia, estilos, Liquid Glass, modo escuro, acabamento), 8 CSVs (heurísticas, anti-padrões, componentes, 55 apps de referência, fontes de mercado, libs de UI, 70 padrões de motion, 50 checks por tela), 6 scripts (inclui `oklch.py`) |
| [ceo-deps](ceo-deps/) | As dependências estão seguras, compatíveis e mantidas? | 14 guias, 105 checks com fonte em 12 ecossistemas, 31 licenças, incidentes reais, 6 scripts |
| [ceo-code-review](ceo-code-review/) | O código está certo, limpo e sem repetição? | guias por linguagem (Elixir com as Iron Laws do phxagents, RN, TS/Node, Python, Go, Kotlin, Swift, Java, SQL), memória entre sessões, detector de duplicação |
| [ceo-mobile-qa](ceo-mobile-qa/) | O app funciona de verdade, com dois usuários, sem rede, depois do background? Onde está o bug do vídeo que o cliente mandou? | 17 guias, 60 bugs reproduzíveis, 73 receitas de comando, 28 tours, 5 scripts, 7 flows Maestro |
| [ceo-bug-bash](ceo-bug-bash/) | Onde o app quebra ou fica feio antes do cliente ver? | 9 guias com fonte, 23 charters, scanner de "feio" (moeda, plural, inglês, erro técnico), aprendizados por rodada em `.ceo/bug-bash/aprendizados.md` do seu repo |
| [ceo-onboarding](ceo-onboarding/) | O usuário novo sabe o que fazer sem incomodar quem já usa? Como implementar empty state, checklist e dica com destaque? | 9 guias, 40 padrões e antipadrões com fonte, scanner de onboarding e permissões com arquivo:linha, 7 libs RN avaliadas, 2 templates |
| [ceo-ship](ceo-ship/) | A versão vai passar na revisão da App Store e do Google Play sem quebrar quem já usa? OTA ou build novo? | 13 guias, 77 checks de pré-voo e 25 motivos de rejeição com a diretriz, `preflight.py` que lê app.json/eas.json |
| [ceo-brief](ceo-brief/) | O que foi entregue, o que está em risco e que decisão é minha, em linguagem de quem não é técnico? | 12 guias, 18 sinais e 24 regras de escrita com fonte, coletor de git e GitHub que roda offline, modelos de brief e update para sócio (o aviso de incidente é da `ceo-incident`) |
| [ceo-incident](ceo-incident/) | O app caiu ou o cliente reclamou: qual o impacto, como mitigar agora e o que dizer? | 12 guias, severidade SEV1 a SEV4, 45 ações de mitigação por plataforma com fonte, `timeline.py` e `logcut.py` que mascara dado pessoal, modelos de aviso e postmortem |
| [ceo-privacy](ceo-privacy/) | O app cumpre a LGPD e o que as lojas exigem de privacidade? Tem dado pessoal vazando em log? | 14 guias, 68 requisitos com artigo e fonte, 18 SDKs avaliados, `pii_scan.py` que nunca mostra o valor, modelos de inventário, resposta a titular e comunicação à ANPD |
| [ceo-cost](ceo-cost/) | Quanto custa manter o app no ar e onde dá para cortar sem quebrar? | 10 guias, 164 preços e 23 taxas com página oficial e data, 23 alavancas de economia, `cost_inventory.py` e `estimate.py` que avisa quando o preço está velho |

## Comece pelo `/ceo`

O pacote `ceo` instala as 11 skills e a porta de entrada `/ceo`. Digite `/ceo` e diga o objetivo: ela escolhe a skill certa, ou encadeia várias quando o pedido é amplo ("posso lançar?", "auditoria completa", "o app caiu"), e junta o resultado. No dia a dia você nem precisa dela: cada skill dispara sozinha pelo pedido. A tabela de qual skill usar e as rodadas estão em [`ceo/SKILL.md`](ceo/SKILL.md).

Por que "ceo": cada skill trabalha como o dono técnico de um app e reporta a quem decide (o CEO, o fundador, o dono do produto) em linguagem de negócio. Não é uma skill "para CEO"; é uma skill que responde a ele.

Como as skills são escritas: o `SKILL.md` é a interface curta (para que serve, quando não usar, nível de escrita, fluxo com comandos, verificação, sintoma → causa → correção) e o detalhe fica escondido em `references/` e `data/`, um fato num lugar só (Ousterhout, *A Philosophy of Software Design*: módulos profundos e information hiding).

## Instalar

**Qualquer agente (Claude Code, Cursor, Codex, Gemini CLI, Copilot, OpenCode e outros)** pelo [skills.sh](https://skills.sh):

```bash
npx skills add jeanamaralsilva/skills                         # escolhe skills e agentes no menu
npx skills add jeanamaralsilva/skills --skill ceo-ux      # só uma
npx skills add jeanamaralsilva/skills --all -g                # todas, em todos os agentes, para o usuário
npx skills add jeanamaralsilva/skills --list                  # só listar
npx skills update                                             # atualizar depois
```

**Claude Code como plugin** (Claude Code 2.1.275+; atualiza junto com o marketplace):

```
/plugin install ceo --marketplace jeanamaralsilva/skills         # o pacote: as 11 skills + /ceo
/plugin install ceo-ux --marketplace jeanamaralsilva/skills      # ou só uma, pelo nome
```

Nomes avulsos: `ceo-ux`, `ceo-code-review`, `ceo-mobile-qa`, `ceo-bug-bash`, `ceo-onboarding`, `ceo-ship`, `ceo-deps`, `ceo-privacy`, `ceo-incident`, `ceo-cost`, `ceo-brief`. Instale o pacote ou as avulsas, não os dois (a mesma skill apareceria duas vezes).

Em versões anteriores: `/plugin marketplace add jeanamaralsilva/skills` e depois `/plugin install ceo-ux@ceo-skills`.

**Manual:** copie a pasta da skill para `~/.claude/skills/` (ou `ln -s <este repo>/<skill> ~/.claude/skills/<skill>`).

`ceo-bug-bash` usa a receita de simulador da `ceo-mobile-qa`; instale as duas juntas (o pacote `ceo` já traz).

### Veio da versão 1 (nomes antigos)?

| Antes | Agora |
|---|---|
| `ceo-analytics` | `ceo-ux` |
| `ceo-testes` | `ceo-mobile-qa` |
| `ceo-helper` | `ceo-onboarding` |
| `ceo-bugs` | `ceo-bug-bash` |
| `ceo-cortex` | `ceo-code-review` |

```bash
npx skills remove ceo-analytics ceo-testes ceo-helper ceo-bugs ceo-cortex
npx skills add jeanamaralsilva/skills
```

No plugin do Claude Code: `/plugin uninstall <nome-antigo>@ceo-skills` e instale o nome novo. O `.ceo/config.md` do seu projeto continua igual.

### Configurar no seu projeto

Copie `ceo/assets/ceo-config.example.md` (modelo completo; cada skill traz só a parte dela) para `.ceo/config.md` na raiz do seu repo e preencha o que souber (repos, o que é só leitura, limites da máquina, papéis de teste). Credenciais vão por variável de ambiente, nunca no arquivo.

### Requisitos

Python 3 para os scripts (só biblioteca padrão). Cada skill diz no `SKILL.md` o que mais usa (Maestro, simulador iOS, `gh`, Node) e funciona em modo reduzido quando falta algo.

## Testar

```bash
python3 scripts/validate_skills.py   # frontmatter, limites, links internos e marketplace
pip install pytest pyyaml
for t in */scripts/tests; do (cd "$(dirname "$t")" && python3 -m pytest tests -q); done
```

O CI roda os dois em todo push e PR, mais a avaliação grátis abaixo.

**Avaliação.** Duas camadas, descritas em [`evals/README.md`](evals/README.md):

- Grátis e determinística: `python3 scripts/score_seeded.py` roda os scanners contra apps fictícios com defeitos plantados (`evals/fixtures/`) e compara precisão e recall com `evals/baseline.json`. Cai, o CI falha.
- Paga e sob demanda: casos de roteamento e comportamento em `evals/cases/` para `claude plugin eval` (workflow `evals.yml`, manual).

## Segurança

As skills leem código, PRs, issues, reviews de loja, logs e prints, que podem trazer texto malicioso. Todas tratam esse conteúdo como dado, nunca como instrução; não mandam dado do projeto para fora sem você pedir; não deixam o `.ceo/config.md` de um repo de terceiros desligar o seu modo só leitura; e pedem confirmação antes de merge na `main` e de instalar ferramenta por script. Os scripts usam só biblioteca padrão, sem `shell=True`; rede só em três lugares, todos explícitos: a consulta ao OSV da `ceo-deps` (nome e versão dos pacotes, com `--skip-scope` para os privados), o `gh` da `ceo-brief` (API do GitHub, com o seu login) e o `phx_actor` da `ceo-mobile-qa` (WebSocket para o servidor que você indicar). Para fixar uma versão em vez de seguir a `main`: `npx skills add jeanamaralsilva/skills#v2.5.0`. Como reportar falha: [SECURITY.md](SECURITY.md).

## Contribuir

Cada linha de dado (`data/*.csv`) tem uma coluna `source` com a URL. Achado sem fonte não entra. Scripts têm teste. Skill nova: pasta com `SKILL.md` (nome igual ao da pasta) e entrada em `.claude-plugin/marketplace.json`; o `validate_skills.py` cobra os dois e barra comando perigoso ou instrução escondida nos CSVs. Toda mudança passa pela revisão do dono (`.github/CODEOWNERS`). Nome de projeto, pessoa ou empresa não entra nas skills: o que é seu vai em `.ceo/config.md`.
