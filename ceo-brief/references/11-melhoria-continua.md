# Melhoria contínua: o app um pouco melhor toda semana

Modo "revisão semanal" e "o que melhorar agora". Público: dev solo ou time pequeno, muitas vezes com agentes de IA escrevendo código. Consultado em 2026-12. O brief continua só leitura: ele mede, propõe e registra a decisão do dono; quem muda código são as outras skills.

Legenda: **[verificado]** = li a fonte oficial nesta pesquisa. **[livro]** = paráfrase de livro, sem abrir o texto. **[secundária]** = só vi citado por terceiros. **[heurística]** = sugestão minha, sem fonte que fixe o número.
Todas as fontes foram consultadas em 2026-12.

---

## 0. Princípios (base de tudo)

| Princípio | O que diz (paráfrase) | Status | Fonte |
|---|---|---|---|
| Programação estratégica vs tática (Ousterhout) | Código que funciona não basta. Programação tática só busca fazer a feature funcionar e acumula complexidade. Programação estratégica trata o design como investimento contínuo: gastar **cerca de 10 a 20% do tempo** em design. Há dois tipos de investimento: **proativo** (pensar em 2 designs, documentar, escolher a abstração limpa antes) e **reativo** (achou problema de design? corrige em vez de remendar por cima). | [livro] *A Philosophy of Software Design*, cap. 3. Não verificado online | Livro, 2ª ed. 2021. Página do autor: https://web.stanford.edu/~ouster/cgi-bin/book.php (não aberta) |
| "Make the change easy, then make the easy change" (Kent Beck) | Para cada mudança: primeiro deixe a mudança fácil (aviso: isso pode ser difícil), depois faça a mudança fácil. Separa a arrumação estrutural da mudança de comportamento. | [secundária] O tweet original (x.com/KentBeck/status/250733358307500032) devolveu HTTP 402. A frase aparece no livro *Tidy First?* e no newsletter do autor | https://tidyfirst.substack.com/p/tidy-first-example (consultado em 2026-12) |
| Regra do escoteiro (Uncle Bob) | "Always leave the campground cleaner than you found it." / "Always check a module in cleaner than when you checked it out." | [verificado] | https://97-things-every-x-should-know.gitbook.io/97-things-every-programmer-should-know/en/thing_08 (consultado em 2026-12) |
| Quadrante da dívida técnica (Fowler) | Dois eixos: imprudente/prudente × deliberada/inadvertida. *Prudente+deliberada*: o time sabe que está assumindo a dívida para lançar antes. *Imprudente+deliberada*: "não temos tempo para design". *Imprudente+inadvertida*: o time não conhece boas práticas. *Prudente+inadvertida*: inevitável; só depois se descobre qual devia ter sido o design. (2009, repostado em 2014) | [verificado] | https://martinfowler.com/bliki/TechnicalDebtQuadrant.html (consultado em 2026-12) |
| DORA: velocidade e estabilidade não são trade-off | 5 métricas. Não compare times diferentes. Não transforme métrica em meta (gera manipulação). Meça uma aplicação ou serviço por vez. A página **não dá números de corte**. | [verificado] | https://dora.dev/guides/dora-metrics/ (consultado em 2026-12) |
| SRE: 100% é o alvo errado | SLI = eventos bons ÷ eventos válidos. Error budget = 100% − SLO. Comece com 5 SLIs ou menos. Janela móvel de 4 semanas. O primeiro SLO não precisa estar certo. | [verificado] | https://sre.google/workbook/implementing-slos/ (consultado em 2026-12) |

---

## 1. DORA adaptado a app mobile + servidor

São três "trilhos" de entrega: **deploy do servidor**, **update OTA (EAS Update)** e **build de loja**. Meça cada um separado, como o DORA recomenda (uma aplicação ou serviço por vez).

| Métrica DORA (nome oficial) | Definição oficial (resumo) | Como medir num app Expo + servidor | Fonte |
|---|---|---|---|
| Change lead time | Do commit até produção | Servidor: commit até deploy. App: merge até OTA publicado, ou até a build ser aprovada na loja (a revisão da loja entra no tempo) | https://dora.dev/guides/dora-metrics/ (consultado em 2026-12) |
| Deployment frequency | Nº de deploys por período | Conte 3 números por semana: deploys do servidor, `eas update:list`, `eas build:list` | idem + https://docs.expo.dev/eas/cli/ (consultado em 2026-12) |
| Failed deployment recovery time | Tempo para recuperar de um deploy que exigiu intervenção | Servidor: até o rollback. OTA: até `eas update:rollback` ou republish. Build de loja: o Play **não volta** quem já atualizou; a saída é nova build ou OTA de correção. Por isso o OTA e o kill switch encurtam esse tempo | https://dora.dev/guides/dora-metrics/ ; https://support.google.com/googleplay/android-developer/answer/6346149 (consultado em 2026-12) |
| Change fail rate | % de deploys que exigiram intervenção imediata | % de releases (de cada trilho) que pediram rollback, hotfix ou OTA de correção | https://dora.dev/guides/dora-metrics/ (consultado em 2026-12) |
| Deployment rework rate | % de deploys não planejados, feitos por causa de incidente em produção | Conte OTAs e builds "de emergência" | idem |

Capacidades do DORA que mais rendem para time pequeno [verificado, lista em https://dora.dev/capabilities/, consultado em 2026-12]: trunk-based development, continuous integration, deployment automation, test automation, monitoring and observability, working in small batches, code maintainability, streamlining change approval.

---

## 2. SLI/SLO e error budget num app pequeno

**Regras do Google SRE** [verificado]:
- SLI como razão (bons/válidos). Disponibilidade e latência são os SLIs mais comuns. Use 5 ou menos.
- Latência com mais de um limite, por exemplo 90% < X ms e 99% < Y ms. O exemplo do livro usa 97% de disponibilidade, 90% < 450 ms e 99% < 900 ms. https://sre.google/workbook/implementing-slos/
- Janela móvel de 4 semanas.
- Política de error budget (exemplo do Google): com o budget estourado, **para tudo que não for P0 ou segurança** até voltar ao SLO. Um incidente que consome mais de 20% do budget em 4 semanas exige postmortem com pelo menos 1 ação P0. A política "não é punição". https://sre.google/workbook/error-budget-policy/ (consultado em 2026-12)

**Aplicação sugerida para um app pequeno** [heurística, tirada das regras acima]:

| SLI | Medição | SLO inicial sugerido |
|---|---|---|
| Disponibilidade da API | requisições não-5xx ÷ total (logs ou APM do servidor) | 99,5% em 4 semanas (budget ≈ 3,6 h) |
| Latência da API | p90 e p99 das rotas críticas | 90% < 300 ms, 99% < 1 s (ajuste pela linha de base) |
| Sessões sem crash no app | crash-free sessions no Sentry ou no Expo Observe | ≥ 99,5% (ver tabela da seção 4) |
| Fluxo crítico ponta a ponta | % de tentativas de login, pagamento etc. que terminam com sucesso (evento de analytics) | definir pela linha de base |

Política mínima de 4 linhas para o projeto: (1) budget estourado → semana de confiabilidade, sem feature nova; (2) incidente que comeu mais de 20% do budget → postmortem; (3) a causa foi fornecedor externo → feature segue, mas registre a dependência; (4) revise o SLO a cada trimestre.

---

## 3. Ciclo de release no Expo: OTA, build, rollout gradual, flags, kill switch

| Ferramenta | Fato verificado | Fonte |
|---|---|---|
| OTA em porcentagem | `eas update --rollout-percentage=10`. Para avançar: `eas update:edit`. Para reverter: `eas update:revert-update-rollout`. Para corrigir no meio do rollout: `--force-end-active-rollout` (EAS CLI 24.9.0 ou mais nova). Só pode haver 1 rollout ativo por branch, plataforma e runtime. Também existe `eas channel:rollout` (rollout por branch) | https://docs.expo.dev/eas-update/rollouts/ (consultado em 2026-12) |
| Rollback de OTA | `eas update:rollback`, `eas update:republish`, `eas update:roll-back-to-embedded` existem no CLI. `eas update:insights GROUPID` mostra "launch, crash, unique-user, and size insights" de um grupo de update | https://docs.expo.dev/eas/cli/ (consultado em 2026-12) |
| Compatibilidade OTA × build | O update precisa ser compatível com o código nativo da build. Política `fingerprint`: o runtime muda quando muda qualquer coisa que afete o nativo (mais seguro, pede mais builds). Política `appVersion`: risco se esquecer de subir a versão. Comparação: `eas fingerprint:compare` | https://docs.expo.dev/eas-update/runtime-versions/ ; https://docs.expo.dev/eas/cli/ (consultado em 2026-12) |
| Limite da Apple para OTA | DPLA 3.3.1(B): código interpretado baixado não pode "change the primary purpose of the Application", não pode contornar assinatura, sandbox ou segurança, e não pode criar loja de apps. O FAQ do Expo diz que updates "need to follow the App Store and Play Store guidelines" | https://developer.apple.com/support/terms/apple-developer-program-license-agreement/ ; https://docs.expo.dev/eas-update/faq/ (consultado em 2026-12) |
| Phased release na App Store | 7 dias: 1%, 2%, 5%, 10%, 20%, 50%, 100%. Pausa de até 30 dias no total. Vale só para quem tem atualização automática; qualquer pessoa pode baixar manualmente | https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases (consultado em 2026-12) |
| Staged rollout no Play | A % não sobe sozinha. Pausar ("halt") para de entregar a novos usuários. Quem já recebeu **continua na versão**; a correção é uma nova release | https://support.google.com/googleplay/android-developer/answer/6346149 (consultado em 2026-12) |

**Feature flags: plano grátis** [verificado nas páginas de preço, consultado em 2026-12]:

| Serviço | Grátis | Fonte |
|---|---|---|
| PostHog | 1M requisições de flag/mês, 1M eventos, 5.000 gravações web, 2.500 gravações mobile, 1.500 respostas de survey. Cotas compartilhadas pela organização | https://posthog.com/pricing |
| Statsig | 2M eventos/mês, checagens de flag ilimitadas, 50.000 session replays/mês, seats ilimitados | https://www.statsig.com/pricing |
| GrowthBook | Cloud Starter: até 3 usuários, 1 projeto, flags e tráfego ilimitados. Self-hosted open source grátis com usuários ilimitados | https://www.growthbook.io/pricing |
| LaunchDarkly | Developer: US$ 0, seats e flags ilimitados, 5 service connections, 1K MAU client-side, 1 projeto, 3 ambientes | https://launchdarkly.com/pricing/ |

**Kill switch** [heurística, montada com os fatos acima]: toda feature nova que tenha risco (pagamento, sync, câmera, push) nasce atrás de uma flag remota cujo valor padrão, se a flag falhar ou estiver offline, é o comportamento seguro. Ordem de reação a incidente: (1) desligar a flag, que leva segundos; (2) reverter o OTA, que leva minutos; (3) pausar o phased release ou o staged rollout; (4) publicar nova build, que leva horas ou dias por causa da revisão. Remova a flag quando ela estiver em 100% há 2 a 4 semanas (vira dívida se ficar).

---

## 4. (c) Tabela: métrica → limite saudável (fonte) → onde ver no Expo/RN

| Métrica | Limite saudável | Fonte (consultado em 2026-12) | Onde ver em Expo/RN |
|---|---|---|---|
| Crash rate percebido pelo usuário (Android) | **< 1,09%** no geral e **< 8%** por modelo de celular (média diária de 28 dias, por DAU). Acima disso o Play pode reduzir a visibilidade e mostrar aviso na loja | [verificado] https://developer.android.com/topic/performance/vitals | Play Console > Android vitals. Alertas por e-mail. O Play marca "emerging issues" (7 dias com problema) e dá 21 dias para corrigir |
| ANR percebido pelo usuário (Android) | **< 0,47%** no geral, **< 8%** por modelo | [verificado] idem | Play Console > Android vitals. O Sentry RN registra ANR como erro |
| Wake locks parciais excessivos | < 5% | [verificado] idem | Play Console > Android vitals |
| Memória (Android, novo) | Ex.: aparelho de 4 GB: foreground < 2,00 GB. Bitmap < 200 MB em background. **O Play pode reduzir a visibilidade a partir de fev/2027** | [verificado] idem | Play Console > Android vitals > Memory |
| Crash-free users / sessions | O Sentry **não recomenda número**. Sugestão: users ≥ 99,5% e sessions ≥ 99,8% em 7 dias, alertando se cair 0,2 pp após uma release | [heurística]. Definições [verificado] em https://docs.sentry.io/product/releases/health/ | Sentry > Releases (`@sentry/react-native`). Expo Observe (`expo-observe`; crash nativo no SDK 57 com expo-observe 57.0.21+, em preview, sem symbolication nativa). `eas update:insights GROUPID` por OTA |
| Cold start | Sentry: bom < 3 s, ruim > 5 s. Warm: bom < 1 s, ruim > 2 s. O Play avisa se o cold start passa de 5 s ou o warm de 2 s. Apple recomenda primeiro frame em ≤ 400 ms (citado pelo Sentry) | [verificado] https://docs.sentry.io/product/dashboards/sentry-dashboards/mobile/mobile-vitals (o número da Apple é [secundária]) | Sentry Mobile Vitals (`app_start_cold/warm`: do início nativo até montar o componente raiz). Expo Observe (cold/warm launch, time to first render, TTI, bundle load). Xcode Organizer > Launch time |
| Frames lentos / congelados | Lento: > 16 ms (60 fps). Congelado: > 700 ms. "No frames in your app should ever take longer than 700ms." Comece eliminando os congelados e priorize ANR | [verificado] https://developer.android.com/topic/performance/vitals/render ; Sentry mobile vitals | Sentry (slow/frozen frames, frame delay). Play Console > Slow rendering |
| Travamento no iOS | Atraso maior que 100 ms numa interação discreta "starts to become noticeable and causes a hang". Trabalho na main thread para atualizar a tela: < 5 ms | [verificado] https://developer.apple.com/documentation/xcode/improving-app-responsiveness | Xcode > Organizer > Hang Rate (compara com a release anterior) |
| Travamento do event loop JS | Sem limite oficial. Acompanhe o Longest Stall Time | [verificado só a métrica] https://docs.sentry.io/platforms/react-native/tracing/instrumentation/automatic-instrumentation/ | Sentry stall tracking |
| Tamanho do bundle JS | Sem limite oficial. Alerte se crescer > 10% numa release | [heurística] | `EXPO_ATLAS=true npx expo export` e depois `npx expo-atlas .expo/atlas.jsonl` [verificado] https://docs.expo.dev/guides/analyzing-bundles/. Não compartilhe o `atlas.jsonl`: ele contém código e variáveis `EXPO_PUBLIC_` |
| Tamanho do app na loja | Sem limite oficial. Acompanhe a tendência | [heurística]. O Organizer mostra App Size [verificado] https://developer.apple.com/documentation/xcode/analyzing-the-performance-of-your-shipping-app | App Store Connect / Xcode Organizer. Play Console (tamanho do app) |
| Nota na loja | Sem limite oficial. O Play pondera **as notas recentes**. A Apple permite resetar a nota resumida a cada versão ("sparingly"), mas as reviews escritas continuam | [verificado] https://support.google.com/googleplay/android-developer/answer/138230 ; https://developer.apple.com/app-store/ratings-and-reviews/ | Play Console > Ratings / Reviews. App Store Connect > Ratings and Reviews |
| Pedido de avaliação | iOS: até 3 vezes em 365 dias. `expo-store-review`: não chame de um botão, não insista, não interrompa tarefa urgente. `isAvailableAsync()` é false no TestFlight | [verificado] Apple (link acima) ; https://docs.expo.dev/versions/latest/sdk/storereview/ | Código do app (dispare depois de um momento de sucesso) |
| Uso por versão / OTA | Sem limite. Serve para saber se é seguro largar versões antigas | [verificado] EAS Insights App usage em preview, grátis durante o preview, `npx expo install expo-insights` (só eventos de cold start) https://docs.expo.dev/eas-insights/app-usage/ | Expo dashboard > Insights. `eas update:insights` |
| SLO do servidor | Ex.: 99,5% de disponibilidade em 4 semanas. Latência em dois limites (p90/p99) | [verificado como método] https://sre.google/workbook/implementing-slos/ | APM ou logs do servidor (Sentry, Grafana, painel do PaaS) |
| DORA | **Sem número oficial**. Acompanhe a tendência do próprio time | [verificado] https://dora.dev/guides/dora-metrics/ | GitHub/CI, `eas build:list`, `eas update:list`, `eas workflow:runs` |

Observação [verificado]: os números do Android vitals usam taxa **por usuário por dia**. O Crashlytics e o Sentry usam taxa **por sessão**, então os números não batem entre ferramentas (https://developer.android.com/topic/performance/vitals).

---

## 5. Loop de feedback do usuário

- **Funil e ativação** [heurística]: defina 1 evento de "ativação" (o primeiro momento de valor, ex.: criou o primeiro item) e um funil de 3 a 5 passos, de instalação até ativação. Revise toda semana a queda entre os passos e por versão do app. Ferramenta: PostHog (1M eventos grátis, verificado acima) ou outra.
- **Reviews da loja** [verificado]: dá para responder a todas as reviews na App Store, e o autor pode editar a dele. No Play é 1 resposta pública por review, sem promoção, e o usuário recebe push e e-mail (links da seção 4).
- **Feedback dentro do app** [heurística]: um botão "Enviar feedback" que anexa versão do app, ID do OTA e plataforma; o PostHog Surveys dá 1.500 respostas grátis por mês [verificado na página de preço].
- **Privacidade do session replay** [verificado]: no PostHog RN, texto, inputs e imagens são mascarados por padrão e senha é sempre mascarada. Componentes de input customizados podem escapar da detecção automática; nesse caso use `PostHogMaskView` ou `accessibilityLabel="ph-no-capture"`. Pause a gravação em telas de pagamento ou login de terceiros. https://posthog.com/docs/session-replay/privacy (consultado em 2026-12). Para LGPD (base legal, consentimento, aviso), siga a skill de privacidade do projeto; não foi verificado aqui.

---

## 6. Loop de aprendizado

- **Gatilhos de postmortem** [verificado, Google SRE]: downtime ou degradação visível acima de um limite; perda de dados; intervenção manual (rollback); tempo de resolução acima do limite; falha no monitoramento (o incidente foi descoberto à mão). O postmortem não culpa pessoas e tem ações de prevenção. https://sre.google/sre-book/postmortem-culture/ (consultado em 2026-12)
- **Defeito recorrente vira automação** [heurística]: na **2ª ocorrência** do mesmo tipo de bug, crie uma regra de lint ou um teste. ESLint `no-restricted-syntax` aceita um seletor AST e uma mensagem [verificado] https://eslint.org/docs/latest/rules/no-restricted-syntax. Ex.: proibir `fetch(` fora do cliente de API; proibir `Alert.alert` com string de erro técnico.
- **Arquivo de aprendizados por projeto**: seção 11 (e).

---

## 7. Higiene de dependências

| Fato | Fonte (consultado em 2026-12) |
|---|---|
| O Expo lança SDK **3 vezes por ano**. Cada SDK tem vida de **cerca de 1 ano** (o SDK 54, de set/2025, recebe correção crítica até o SDK de set/out 2026). O changelog do SDK 57 (30/06/2026, RN 0.86) diz que o Expo estuda um modelo com upgrades não quebradores entre releases maiores | [verificado] https://expo.dev/changelog/sdk-57 |
| Comandos de upgrade (passo do dono ou da `ceo-deps`, nunca do brief): `npx expo install expo@^<SDK alvo> --fix`, `npx expo-doctor@latest`. Com CNG, as pastas `android/` e `ios/` geradas são recriadas (só se estiverem no `.gitignore` e o `git status` estiver limpo). Depois, nova development build | [verificado] idem |
| `npx expo install --check` sai com código diferente de zero no CI se houver versão incompatível. `--fix` corrige sempre | [verificado] https://docs.expo.dev/more/expo-cli/ |
| Renovate `config:best-practices`: estende `config:recommended` e adiciona minimum release age de 3 dias para npm, lock file maintenance semanal (segunda cedo), pin de devDependencies, detecção de pacote abandonado (1 ano sem release) e pin de digest de GitHub Actions | [verificado] https://docs.renovatebot.com/presets-config/ |
| `minimumReleaseAge`: "Time required before a new release is considered stable". `dependencyDashboard`: issue com o painel de dependências | [verificado] https://docs.renovatebot.com/configuration-options/ |

Cadência sugerida [heurística]: Renovate com `config:best-practices`, agrupando os pacotes Expo e deixando os SDKs do Expo **fora** do automerge (o upgrade de SDK é manual). Patch e minor de devDependencies com automerge se o CI passar. Upgrade de SDK 1 a 2 vezes por ano, até 4 a 8 semanas depois do lançamento, e nunca ficar mais de 1 SDK atrás do suporte.

---

## 8. (a) Ritual semanal de 30 minutos

Mesmo dia e hora toda semana. Ordem: **o que está quebrando usuário → o que vai quebrar → o que os usuários dizem → como estamos entregando → dívida → decisão.** O agente pode preparar os itens 1 a 4 antes e trazer só os números.

| Min | Olhar | Onde / comando | Decidir |
|---|---|---|---|
| 0 a 6 | **Estabilidade do app** | Sentry > Releases (crash-free users/sessions de 7 dias, issues novos por release). Play Console > Android vitals (crash < 1,09%, ANR < 0,47%, emerging issues). Xcode Organizer (Crashes, Hang Rate). Último OTA: `eas update:list` e `eas update:insights <GROUPID>` | Algum limite passou, ou a release nova piorou? Então isso é a prioridade 1 da semana. Rollout em andamento: avançar, pausar ou reverter (`eas update:edit` / `eas update:revert-update-rollout`) |
| 6 a 10 | **Servidor** | Error budget de 4 semanas (disponibilidade, p90/p99). Top 5 erros 5xx. Jobs com falha | Budget estourado → semana de confiabilidade (política da seção 2). Incidente que comeu mais de 20% do budget → abrir postmortem |
| 10 a 15 | **Usuários** | Reviews novas no Play e na App Store (responder todas as de 1 a 3 estrelas). Feedback dentro do app e suporte. Funil de ativação no analytics, comparado com a semana anterior | Juntar as reclamações em temas. Tema com 3 ou mais relatos entra no backlog com score (seção 10) |
| 15 a 20 | **Entrega (DORA simplificado)** | Contar deploys do servidor, OTAs (`eas update:list`) e builds (`eas build:list`). Quantos exigiram rollback ou hotfix. Tempo de recuperação. `eas workflow:runs` e testes Maestro instáveis (EAS Insights > Maestro) | Change fail rate subindo → lotes menores ou mais teste no fluxo que falhou. Teste instável → corrigir ou isolar na mesma semana |
| 20 a 25 | **Dívida e aprendizados** | Arquivo `.ceo/divida.md` / `.ceo/aprendizados.md` (seção 11). Itens novos da semana. Algum bug se repetiu? | Bug repetido → criar regra de lint ou teste. Dívida com "juro" crescente sobe de prioridade |
| 25 a 30 | **Decisão** | Score da seção 10 | Escolher **1 melhoria** (no máximo 2) para a semana, mais o item de confiabilidade se houver. Se o dono pedir, anotar a decisão, com data, em `.ceo/aprendizados.md`. Confirmar que cerca de 10 a 20% do tempo da semana está reservado para investimento (Ousterhout) |

---

## 9. (b) Checklist mensal (cerca de 60 a 90 min, substitui o ritual semanal da semana)

1. **Dependências**: painel do Renovate (PRs paradas, pacotes abandonados); `npx expo install --check`; `npx expo-doctor@latest`; `npm audit` ou equivalente. Ver em qual SDK do Expo o app está e quando ele perde suporte (seção 7).
2. **Desempenho**: comparar com o mês anterior cold start (Sentry ou Expo Observe), frames congelados, hang rate, memória no Android vitals (vale para visibilidade a partir de fev/2027) e bundle JS (Expo Atlas).
3. **Tamanho do app** na App Store Connect e no Play. Investigar se cresceu mais de 10%.
4. **SLOs**: o SLO ainda reflete o que o usuário sente? Comparar as quedas de SLO com os tickets reais (SRE: iterar).
5. **Feature flags**: remover as que estão em 100% há mais de 2 a 4 semanas e as de experimento já encerrado.
6. **Postmortems**: as ações P0 foram feitas? Fechar ou reagendar.
7. **Dívida**: reavaliar o top 5 de `.ceo/divida.md` com o score; arquivar o que foi pago; somar o "juro" observado.
8. **Privacidade**: revisar o mascaramento do session replay em telas novas; conferir se eventos de analytics não carregam dado pessoal.
9. **Loja**: tendência da nota; responder reviews antigas que ficaram sem resposta; avaliar (raramente) resetar a nota na App Store depois de uma versão que corrigiu a causa das notas ruins.
10. **Uso por versão** (EAS Insights): quantos usuários ainda estão em builds antigas. Decidir se força update (versão mínima) ou se mantém compatibilidade no servidor.
11. **Ritual**: o ritual semanal foi feito em todas as semanas? Se não, encurtar.

---

## 10. (d) Regras para escolher a próxima melhoria

**Passo 1: filtros que passam na frente da fila** (em ordem):
1. Segurança, perda de dados ou vazamento entre contas.
2. Limite oficial estourado (Android vitals de crash ou ANR, error budget). O Play ensina: "fix the crashes and ANRs affecting the most users"; com problema geral e por aparelho ao mesmo tempo, ataque primeiro o maior cluster geral [verificado, Android vitals].
3. Regressão da última release (piorou depois do deploy) → rollback ou flag antes de investigar.

**Passo 2: score para o resto** [heurística]:

`score = (impacto × frequência) ÷ custo`

| Fator | 1 | 3 | 5 |
|---|---|---|---|
| Impacto (por ocorrência) | incômodo visual | atrasa ou confunde uma tarefa | bloqueia a tarefa, perde dinheiro ou dado, crash |
| Frequência (usuários afetados por semana, com dado de Sentry, analytics ou reviews) | < 1% | 1 a 10% | > 10% ou fluxo principal |
| Custo (tamanho) | ≤ 2 h | ≤ 1 dia | ≥ 3 dias |

Regras de desempate e de ajuste:
- **Juro da dívida**: se a dívida deixa toda mudança numa área mais lenta e a área será mexida nas próximas 4 semanas, multiplique o impacto por 2 (Beck: deixe a mudança fácil primeiro; Ousterhout: investimento reativo).
- **Pague a dívida junto com a feature**: dívida que fica no caminho da feature da semana é paga no mesmo PR, como passo separado ("make the change easy"), e não entra na fila.
- **Não otimize o que já está dentro do limite**, a menos que a tendência esteja piorando há 2 semanas seguidas.
- **2ª ocorrência = automatizar**: bug que voltou ganha +2 no impacto e só fecha com teste ou regra de lint.
- **Limite de WIP**: 1 melhoria por semana por pessoa. Melhoria que passa de 3 dias é quebrada ou vira projeto.
- **Orçamento**: cerca de 10 a 20% do tempo em investimento (Ousterhout). Se o budget de confiabilidade estourou, vai para 100% nessa semana (política SRE).

---

## 11. (e) Como um agente de IA deve manter o arquivo de "dívida e aprendizados"

**Onde**: um arquivo de aprendizados por projeto, o mesmo para todas as skills: `.ceo/aprendizados.md` (a `ceo-bug-bash` já escreve nele), mais `.ceo/divida.md` para a dívida. Se `.ceo/` entra no git ou fica só local (`.git/info/exclude`) é decisão do dono, como em `ceo-bug-bash/references/05-aprendizados.md`. Se o time quer os dois versionados e revisados em PR, mova para `docs/` e diga isso numa linha do `CLAUDE.md` ou `AGENTS.md`, com quando ler. O AGENTS.md é o "README for agents"; o arquivo mais próximo do código editado tem precedência [verificado https://agents.md/]. Mantenha cada arquivo **com menos de cerca de 200 linhas**: a doc do Claude Code recomenda CLAUDE.md abaixo de 200 linhas porque "longer files consume more context and reduce adherence", e lembra que um `@import` carrega o arquivo inteiro sempre [verificado https://code.claude.com/docs/en/memory, consultado em 2026-12]. Por isso, referencie os arquivos pelo caminho, sem `@`, e leia sob demanda.

**Formato de uma entrada em `.ceo/divida.md`**:
```
## D-012 · Sync offline duplica pedido ao reconectar
- Data: 2026-12-09 · Quadrante (Fowler): prudente-deliberada
- Onde: src/sync/queue.ts:88 · Área: pedidos
- Juro (custo de manter): cada feature de pedido pede teste manual de reconexão (~1 h)
- Gatilho para pagar: próxima mudança em pedidos OU 2º relato de usuário
- Score: impacto 5 × freq 3 ÷ custo 3 = 5 · Status: aberto · Origem: PR #231
```

**Formato em `.ceo/aprendizados.md`**: o mesmo da `ceo-bug-bash` (`references/05-aprendizados.md`), uma linha por aprendizado na seção que já existe: `- [AAAA-MM-DD] padrão → onde procurar da próxima vez (evidência)`. Para incidente ou decisão, a linha diz causa raiz, regra e se virou automação:
```
- [2026-12-09] push não chegava em build de produção iOS: entitlement aps-environment faltando → conferir app.config antes de build de loja; regra virou teste tests/push.spec.ts (PR #240)
```

**Regras para o agente**:
1. **Ler antes de agir**: ao começar uma tarefa, procure (grep) a área ou arquivo em `.ceo/divida.md` e `.ceo/aprendizados.md` e siga as regras que se aplicam.
2. **Registrar no mesmo PR**: se o agente tomar um atalho consciente (dívida deliberada), ele cria a entrada D-xxx no mesmo PR, com gatilho para pagar. Dívida sem entrada não existe para o time.
3. **Não pagar dívida fora do escopo**: o agente registra, mas não corrige dívida que não está no caminho da tarefa (regra do escoteiro só no código que já está tocando).
4. **Aprendizado só com causa raiz**: uma entrada por incidente ou bug corrigido que tenha uma lição reaproveitável. Nada de "corrigi o bug X".
5. **2ª ocorrência = propor automação**: se o bug bate com um aprendizado já registrado, o agente propõe regra de lint ou teste e anota o link na entrada.
6. **Fatos, não opinião**: arquivo:linha, número de PR ou issue, métrica com a fonte. Marque como "suposição" o que não foi verificado.
7. **Podar todo mês**: mover itens pagos ou obsoletos para `.ceo/arquivo/` e fundir aprendizados repetidos, mantendo menos de 200 linhas.
8. **Nunca guardar segredo, dado pessoal ou dump de produção** nesses arquivos (podem ir para o git, se o dono decidir, e sempre vão para o contexto do agente).

---

## 12. Lacunas e incertezas da pesquisa

- O texto de Ousterhout (10 a 20%, investimento proativo e reativo) é paráfrase de memória do livro; não foi conferido no texto.
- O tweet original de Kent Beck não abriu (HTTP 402); a frase foi confirmada só por fontes secundárias e pelo newsletter dele.
- A página de responsividade da Apple só abriu pela versão JSON da doc. O número de 400 ms para o primeiro frame vem citado pelo Sentry, não da Apple diretamente.
- O EAS Insights App usage e o error reporting do Expo Observe estão em **preview**; a página de introdução do Observe e o changelog divergem sobre crash reporting. Confira de novo antes de depender deles.
- Os limites de crash-free do Sentry, de tamanho de app e de bundle não têm fonte oficial; os números das linhas marcadas [heurística] são sugestão.
- Preços e planos grátis mudam com frequência; confira antes de recomendar.
