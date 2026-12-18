# Revisão semanal de melhoria (para o dono)

Modo "revisão semanal" e "o que melhorar agora". A brief mede, propõe 1 melhoria e registra a decisão do dono se ele pedir; quem muda código são as outras skills. Consultado em 2026-12. **[heurística]** = sugestão sem fonte que fixe o número.

## Onde está cada número (não repita aqui)

| Assunto | Dono |
|---|---|
| Limites de crash, ANR, wake lock e memória (Android vitals) | `ceo-mobile-qa/references/09-performance-e-memoria.md` |
| Crash-free e como medir impacto durante incidente | `ceo-incident/references/01-sinais-e-triagem.md` |
| Postmortem, gatilhos e ações | `ceo-incident/references/07-postmortem.md` |
| OTA em porcentagem, phased release, staged rollout, rollback, planos grátis de feature flag | `ceo-ship/references/07-lancamento-gradual-e-rollback.md` |
| SDK do Expo, Renovate, `expo install --check`, abandono de pacote | `ceo-deps/references/08-ciclo-de-vida-e-bots.md` |
| Cold start, frames, bundle, tamanho do app | `ceo-ux/references/17-performance-cross-platform.md` |
| Custo do mês | `ceo-cost` |
| Dívida no código, design (Ousterhout), SLI/SLO do servidor, bug repetido virando regra de lint (`no-restricted-syntax`) | `ceo-code-review` (`references/software-design.md`, `references/distributed-systems.md`, `references/lang-react-native.md`) |
| Métricas de entrega (DORA) no brief | `references/02-traduzir-sinais.md` |

Sem a skill instalada: diga "não verificado" e de onde o número viria.

## Ritual de 30 minutos

Mesmo dia e hora toda semana. Ordem: o que quebra usuário, o que vai quebrar, o que os usuários dizem, como estamos entregando, dívida, decisão. Traga os números prontos; o dono só decide.

| Min | Olhar | Decidir |
|---|---|---|
| 0 a 6 | Estabilidade do app (crash, ANR, release nova pior que a anterior) | Limite passou ou release piorou: prioridade 1 da semana |
| 6 a 10 | Servidor (erros 5xx, jobs com falha, SLO se houver) | Estourou: semana de confiabilidade |
| 10 a 15 | Reviews da loja, suporte, funil de ativação contra a semana anterior | Tema com 3 ou mais relatos entra no backlog com score |
| 15 a 20 | Entrega: deploys, OTAs, builds; quantos pediram rollback ou hotfix (`scripts/collect.py`) | Falha subindo: lotes menores ou teste no fluxo que falhou |
| 20 a 25 | Dívida e aprendizados da semana; bug que se repetiu | Bug repetido vira teste ou regra de lint |
| 25 a 30 | Score abaixo | 1 melhoria (no máximo 2) e o porquê, com o número que a justifica |

Uma vez por mês, troque o ritual por 60 a 90 min: dependências (`ceo-deps`), desempenho e tamanho do app contra o mês anterior, flags em 100% há mais de 4 semanas, ações de postmortem abertas, top 5 da dívida, usuários em versões antigas.

Fatos que ainda não têm outro dono (conferidos em 2026-12):
- Nota na loja: o Play pondera as notas recentes; a Apple deixa resetar a nota resumida a cada versão, com moderação, e as reviews escritas ficam. Pedido de avaliação no iOS: até 3 vezes em 365 dias; `expo-store-review` não deve ser chamado de um botão e `isAvailableAsync()` é false no TestFlight (https://developer.apple.com/app-store/ratings-and-reviews/ ; https://support.google.com/googleplay/android-developer/answer/138230 ; https://docs.expo.dev/versions/latest/sdk/storereview/).
- OTA não pode mudar o propósito principal do app nem contornar a segurança (Apple DPLA 3.3.1(B): https://developer.apple.com/support/terms/apple-developer-program-license-agreement/).
- Session replay (PostHog RN): texto, inputs e imagens mascarados por padrão; input customizado pode escapar, use `PostHogMaskView` (https://posthog.com/docs/session-replay/privacy). Base legal e consentimento: `ceo-privacy`.

## Escolher a próxima melhoria

Passam na frente, nesta ordem: (1) segurança, perda de dados ou vazamento entre contas; (2) limite oficial estourado (Android vitals, SLO); (3) regressão da última release: voltar ou desligar por flag antes de investigar.

Para o resto, `score = (impacto × frequência) ÷ custo` [heurística]:

| Fator | 1 | 3 | 5 |
|---|---|---|---|
| Impacto | incômodo visual | atrasa ou confunde uma tarefa | bloqueia a tarefa, perde dinheiro ou dado, crash |
| Frequência (com dado de monitoramento, analytics ou reviews) | < 1% dos usuários | 1 a 10% | > 10% ou fluxo principal |
| Custo | ≤ 2 h | ≤ 1 dia | ≥ 3 dias |

Ajustes: dívida que atrasa uma área que vai mudar nas próximas 4 semanas dobra o impacto; bug que voltou ganha +2 e só fecha com teste; 1 melhoria por semana por pessoa; não otimize o que está dentro do limite sem tendência de piora de 2 semanas; reserve cerca de 10 a 20% do tempo para investimento (Ousterhout, *A Philosophy of Software Design*, cap. 3, paráfrase do livro).

## Onde fica a decisão

Só se o dono pedir. Com `.ceo/config.md` em `read_only: true`, a decisão fica só no chat. Fora disso, uma linha em `.ceo/aprendizados.md` no formato da `ceo-bug-bash` (`ceo-bug-bash/references/05-aprendizados.md`): `- [AAAA-MM-DD] decisão → por quê (número e fonte)`. `.ceo/` fica fora do git por `.git/info/exclude` (`SKILL.md`, regra "Só leitura"). Nunca segredo, dado pessoal ou dump de produção nesse arquivo.
