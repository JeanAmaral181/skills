# Suíte de testes automatizados do app (Expo / React Native + servidor)

Quando usar: o app não tem testes, a suíte é instável, vai entrar feature nova de risco, ou um bug achado na sessão precisa virar teste. A sessão no simulador acha o bug; esta suíte impede que ele volte. A regra "correção vem com teste" está no `SKILL.md`; aqui fica o como: camada mais baixa que reproduz (seção 6).

Fluxo curto: (1) ver versões (anexo `15-anexo-versoes-e-setup.md`, seção A); (2) montar a base com o setup verificado (anexo, seção B) se não existir; (3) escolher camada por risco (seções 1 e 2); (4) deixar confiável (seção 3); (5) ligar no CI com custo conhecido (seção 4); (6) plano de teste da feature (seção 9).
 Todas as fontes foram consultadas em 2026-12 (a coluna "Fonte" vale como "consultado em 2026-12"). Legenda:
- **[V]**: verificado em página aberta ou em comando rodado nesta pesquisa.
- **[L]**: verificado rodando localmente num app Expo novo (anexo, seção B).
- **[NV]**: não verificado, é recomendação ou inferência.
- **[livro]**: vem de livro e não foi conferido numa página.

---

## 1. Qual teste em qual camada

Filosofia de base:
- **Pirâmide** (Fowler): testes de granularidades diferentes, menos testes quanto mais alto o nível. "Push your tests as far down the test pyramid as you can." [V] (https://martinfowler.com/articles/practical-test-pyramid.html)
- **Troféu** (Kent C. Dodds): a ênfase vai para integração. "The more your tests resemble the way your software is used, the more confidence they can give you." [V] (https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications)

Para app RN isso vira uma regra simples: muito teste de tela com RNTL e rede falsa (MSW), pouco E2E e só nos fluxos vitais.

| Camada | O que testar | Ferramenta | Quando NÃO usar | Fonte |
|---|---|---|---|---|
| Estática | tipos, lint | `tsc --noEmit`, ESLint (o RN já vem com os dois configurados) [V] | nunca pule | https://reactnative.dev/docs/testing-overview |
| Lógica pura | formatação, regras de negócio, datas, reducers, parsers | Jest + `jest-expo` [V] | quando a lógica só existe dentro do componente (extraia antes) | https://docs.expo.dev/develop/unit-testing/ |
| Hooks | hooks com estado ou efeito | `renderHook` do RNTL, **assíncrono no v14** (`await renderHook`) [V] | hook trivial que só repassa dados (teste pela tela) | https://oss.callstack.com/react-native-testing-library/docs/start/migration-v14 |
| Componente / tela (integração) | o que o usuário vê e faz: estados de carregando, vazio, erro e sucesso | RNTL 14: `await render`, `userEvent.setup()` e queries por role, label e texto [V] | não teste props nem estado interno, e evite query por testID (doc do RN) [V] | https://reactnative.dev/docs/testing-overview , https://oss.callstack.com/react-native-testing-library/docs/api/queries |
| Navegação (Expo Router) | rotas, deep link, parâmetros | `renderRouter` + `testRouter` e os matchers `toHavePathname`, `toHaveSegments`, `toHaveSearchParams` [V] | | https://docs.expo.dev/router/reference/testing/ |
| Camada de dados | chamadas HTTP reais do app contra um servidor falso | MSW `msw/node` no Jest [V][L] | não use `jest.mock` do fetch (o mock some com o contrato) [NV] | https://mswjs.io/docs/integrations/node |
| Contrato app↔servidor | o shape do payload não diverge | schema zod compartilhado + fixtures validadas pelo schema; Pact quando os times são separados | | ver seção 1.1 |
| E2E | 3 a 10 fluxos vitais num build real (login, compra, sync) | **Maestro** (padrão para Expo, roda no EAS Workflows) ou Detox | detalhe de UI, variação de formulário, erro de validação (isso desce para o RNTL) | https://reactnative.dev/docs/testing-overview , https://docs.expo.dev/eas/workflows/examples/e2e-tests/ |
| Snapshot | só um trecho pequeno e estável, se houver | `toMatchSnapshot` | tela inteira. O doc do RN: o snapshot "é considerado correto mesmo quando a saída está errada" e é tentador rodar `-u`. A Expo recomenda E2E para UI [V] | https://reactnative.dev/docs/testing-overview , https://docs.expo.dev/develop/unit-testing/ |
| Visual | regressão de pixel em telas-chave | Maestro `assertScreenshot` (`thresholdPercentage`, padrão 95) [V]; Storybook (on-device ou react-native-web-vite) [V] | PR de feature com UI ainda mudando | https://docs.maestro.dev/reference/commands-available/assertscreenshot.md , https://storybook.js.org/docs/get-started/frameworks/react-native-web-vite |
| Performance | re-render de lista ou tela pesada | Reassure (`measureRenders`, arquivo `.perf-test.tsx`, baseline × atual, roda 10x por branch) [V] | app pequeno sem tela de lista pesada | https://oss.callstack.com/reassure/docs/installation |
| Acessibilidade | role, nome acessível e estado de controles | queries `*ByRole` + matchers `toHaveAccessibleName`, `toBeDisabled`, `toBeChecked`, `toBeExpanded`, `toBeBusy` [V]; passada manual com VoiceOver (aparelho) e TalkBack [V] | | https://oss.callstack.com/react-native-testing-library/docs/api/jest-matchers , https://reactnative.dev/docs/accessibility |

### 1.1 Contrato entre app e servidor

| Opção | Como funciona | Quando escolher | Fonte |
|---|---|---|---|
| Schema zod compartilhado (monorepo TS) | O app faz `safeParse` na borda e trata falha como erro de UI. O servidor testa as próprias respostas com o mesmo schema. As fixtures do MSW passam pelo schema num teste. `z.infer` gera o tipo [V] | o mesmo time cuida de app e servidor, os dois em TS | https://zod.dev/basics |
| Teste de contrato no app (feito aqui) | O handler MSW devolve um payload sem um campo, e o teste exige a tela de erro em vez de crash [L] | sempre, é barato | seção 7 |
| Servidor não-TS (ex.: Elixir/Phoenix) | A fonte única vira OpenAPI ou JSON Schema, e cada lado valida as fixtures contra ela [NV] | backend em outra linguagem | |
| Pact (CDC) | O teste do consumidor roda contra o mock provider e gera o pact file. O provider reexecuta as interações, e `can-i-deploy` fecha o portão [V] | times separados ou vários consumidores | https://docs.pact.io/getting_started/how_pact_works |
| Pact para mobile | Use `record-release`, não `record-deployment`: app de loja tem "multiple concurrent versions" em produção [V] | o servidor precisa continuar aceitando versões antigas do app | https://docs.pact.io/pact_broker/recording_deployments_and_releases |

Regra de mobile [NV]: o contrato precisa valer para **todas as versões do app ainda em uso**, não só para a última. Mudança que quebra o contrato exige campo novo e opcional, ou versão nova do endpoint.

### 1.2 Maestro × Detox (para Expo)

| Critério | Maestro | Detox | Fonte |
|---|---|---|---|
| Modelo | caixa-preta, YAML, espera automática até a tela "assentar", "sem sleep manual" [V] | caixa-cinza: espera rede, timers, animações, thread JS e layout antes de cada passo [V] | https://docs.maestro.dev/get-started/how-maestro-works.md , https://wix.github.io/Detox/docs/articles/how-detox-works |
| Expo | job nativo `type: maestro` no EAS Workflows (em **alpha**) [V] | "There is no special support for Expo projects in Detox" [V] | https://docs.expo.dev/eas/workflows/syntax/ , https://wix.github.io/Detox/docs/introduction/environment-setup |
| Versões de RN | sem dependência do RN (opera no nível do aparelho) [V] | oficial só para RN 0.77 a 0.84; o SDK 57 (0.86) e o 58 (0.88) ficam fora do testado [V] | idem |
| Recursos úteis | `setPermissions`, `clearState`, `clearKeychain`, `openLink` (deep link), `killApp`/`stopApp`, `retry`, `takeScreenshot`/`assertScreenshot`, `setLocation`, `addMedia` [V]. `setAirplaneMode` **só funciona no Android** (no iOS passa sem efeito) [V] | sincronização fina, bom para app com muita animação | https://docs.maestro.dev/reference/commands-available.md |
| Seletores | `text` e `id` são regex. O doc indica `id` para conteúdo dinâmico, ícone sem texto e app traduzido [V] | por testID ou label | https://docs.maestro.dev/reference/selectors/core-selectors.md |

**Decisão padrão [NV]:** Maestro. Escolha Detox só se o time já opera build nativo próprio e precisa da sincronização caixa-cinza. O Mattermost usa os dois; o Bluesky usa só Maestro (seção 8).

Os comandos de IA do Maestro (`assertWithAI`, `assertNoDefectsWithAI`) existem [V], mas não são determinísticos. Não use como portão de PR [NV].

---

## 2. O que testar primeiro num app real (por risco)

Ordem: o que dá prejuízo, perda de dado ou trava o usuário fora do app. O doc do RN cita "authentication flow, core functionalities, payments" como alvos de E2E [V] (https://reactnative.dev/docs/testing-overview).

| Prioridade | Área | Teste mínimo | Camada | Fonte |
|---|---|---|---|---|
| 1 | Auth | login ok e errado, token expirado → refresh → repete a chamada uma vez, logout limpa cache e keychain | RNTL+MSW (401 → refresh) + 1 E2E com `clearKeychain` | Maestro commands [V] |
| 1 | Pagamento | toque duplo não cobra duas vezes; timeout do servidor não vira "pago"; retorno do provedor tratado | RNTL+MSW (gate + contador, seção 5) + E2E em sandbox | [L] |
| 1 | Sync offline | fila local sobrevive a kill; ao reconectar envia uma vez só, na ordem; conflito resolvido | Jest (lógica da fila) + MSW (erro → sucesso) + E2E Android com `setAirplaneMode` | [V] Android only |
| 2 | Migração de banco local | cada migração roda a partir do schema de **cada versão publicada**, com dados reais | Jest com driver SQLite em Node [NV]. Atenção: o `jest-expo` mocka a parte nativa do SDK [V], então expo-sqlite não roda SQL de verdade no Jest. Complete com E2E de upgrade (instala o build antigo, cria dados, instala o novo por cima) [NV] | https://docs.expo.dev/develop/unit-testing/ |
| 2 | Push | o payload vira a navegação certa (função pura); app fechado, em background e em primeiro plano | Jest + E2E com `xcrun simctl push <device> <bundle> payload.json` (só push remoto de app, até 4096 bytes) [V] | `xcrun simctl help push` (Xcode local) |
| 2 | Permissões | negar, conceder e "perguntar de novo"; a tela de fallback aparece | E2E: `launchApp` com permissions / `setPermissions` [V]; iOS: `xcrun simctl privacy <device> grant\|revoke\|reset <service>` [V] | Maestro + `xcrun simctl help privacy` |
| 2 | Datas e fuso | virada de dia, horário de verão, fim de mês, servidor em UTC e usuário em −03:00 | Jest com `jest.useFakeTimers({ now })` / `jest.setSystemTime` [V]; rode a suíte em mais de um `TZ` [L]. O Expensify fixa `TZ=utc` no script de teste [V] | https://jestjs.io/docs/jest-object , package.json do Expensify |
| 3 | Deep link | rota com parâmetro, usuário deslogado → login → volta ao destino | `renderRouter` com `initialUrl` [V] + Maestro `openLink` | https://docs.expo.dev/router/reference/testing/ |
| 3 | Acessibilidade e fonte grande | controles com role e nome; layout não quebra | RNTL `*ByRole` + passada manual | https://reactnative.dev/docs/accessibility |

---

## 3. Testes confiáveis

| Regra | Como | Fonte |
|---|---|---|
| Nada de sleep | "Never use bare sleeps to wait for asynchonous responses: use a callback or polling." No RNTL use `findBy*` (timeout padrão de 1000 ms) ou `waitFor`. No E2E, a espera automática do Maestro e do Detox | https://martinfowler.com/articles/nonDeterminism.html , https://oss.callstack.com/react-native-testing-library/docs/api/queries |
| Relógio controlado | "Always wrap the system clock". No Jest: `jest.useFakeTimers({ now })`, `jest.setSystemTime()`, `jest.advanceTimersByTimeAsync()` (roda as promises antes dos timers) | https://jestjs.io/docs/jest-object |
| userEvent com fake timers | `userEvent.setup({ advanceTimers: jest.advanceTimersByTime })` e avance o tempo dentro de `act` (`await act(() => jest.advanceTimersByTimeAsync(ms))`), senão aparece warning de act [L]. O `press` leva no mínimo 130 ms em tempo real [V] | https://oss.callstack.com/react-native-testing-library/docs/api/events/user-event |
| Servidor "segura" a resposta sem sleep | No handler MSW, `await gate`, uma promise que o teste resolve na hora certa. Para timeout, `delay('infinite')` + fake timers [L] | seção 7 |
| Requisição sem handler falha o teste | `server.listen({ onUnhandledFrame: 'error' })` (no MSW 3 o `onUnhandledRequest` virou `onUnhandledFrame`) [V][L] | https://mswjs.io/docs/api/setup-server/listen |
| Isolamento | `server.resetHandlers()` em `afterEach`; cada teste monta o próprio estado; `--randomize` revela dependência de ordem [V][L] | https://jestjs.io/docs/configuration |
| Efeito assíncrono: espere, não afirme na hora | Erro real achado aqui: `expect(calls).toBe(1)` logo após o toque falhou 1 vez em ~6 (a requisição ainda não tinha chegado ao handler). Correção: `await waitFor(() => expect(calls).toBe(1))`. Depois disso, 0 falhas em 20 execuções aleatórias [L] | seção 7 |
| Prove que o teste pega o bug | Remova a proteção do código e o teste tem que falhar. Feito aqui com o guard do toque duplo e com o descarte de resposta atrasada [L] | seção 7 |
| Dados determinísticos | Fixtures fixas e validadas pelo schema. Sem `Math.random`/`Date.now` sem controle. No E2E, seed do servidor de teste por execução (o Bluesky sobe um mock server via `__e2e__/setupServer.js` + `dev-env`) [V] | GitHub bluesky-social/social-app |
| Query acessível × testID | Ordem prática: `ByRole` (com `name`) → `ByLabelText` → `ByText`/`ByPlaceholderText` → `ByTestId` como último recurso (RNTL e doc do RN) [V]. No Maestro, `id` é a escolha para texto dinâmico ou traduzido [V] | RNTL queries; Maestro core selectors |
| Teste flaky | 1) reproduza com `--randomize --seed=<n>`; 2) quarentena com limite ("only allow 8 tests in quarantine") [V]; 3) retry só como diagnóstico: `jest.retryTimes(n, { logErrorsBeforeRetry: true })` (só no runner jest-circus) [V], `retries` + `retry_failed_only` no job maestro do EAS [V]; 4) o Mattermost tem um workflow "flake verify" que roda o spec N vezes no PR e na main e só considera corrigido se a main reproduzir a falha [V] | https://martinfowler.com/articles/nonDeterminism.html , https://jestjs.io/docs/jest-object , mattermost-mobile `.github/workflows/e2e-flake-verify.yml` |
| Promessa pendurada | Teste que falha com o gate ainda fechado deixa a requisição presa: aparece "Jest did not exit one second after the test run" [L]. Solte o gate em `finally` ou no `afterEach` [NV] | [L] |

---

## 4. CI: o que roda quando

| Momento | O que roda | Alvo de tempo [NV] | Exemplo real [V] |
|---|---|---|---|
| Todo PR | lint, `tsc`, Jest (sharded), teste de contrato (fixtures × schema) | < 10 min | Bluesky: lint + typecheck ios/android/web + Jest com `--shard` em todo PR. Expensify: Jest em 16 shards e `--changedSince=HEAD^1` no PR |
| PR que toca tela pesada | Reassure (baseline da main × PR) | +5 a 15 min | Expensify: `reassurePerformanceTests.yml` em `pull_request`, com baseline em cache |
| PR pronto para revisão (label ou não-draft) | E2E smoke: 3 a 8 flows Maestro em 1 plataforma | 15 a 30 min | Mattermost: E2E dispara pela label `E2E/Run`, draft não roda, filtro de path pula PR sem impacto no app |
| Noturno | E2E completo nas 2 plataformas, Jest com outro `TZ`, verificação de contrato contra staging, relatório de flaky | livre | Bluesky: `nightly-e2e.yml`, cron `0 4 * * *`, Maestro 2.10.0 fixado com checksum |
| Antes de release | E2E em aparelho real ou nuvem, passada manual de VoiceOver/TalkBack, upgrade com migração de banco | | |

Fontes da tabela: bluesky-social/social-app `.github/workflows/{lint,nightly-e2e}.yml`; Expensify/App `.github/workflows/{test,reassurePerformanceTests}.yml`; mattermost-mobile `.github/workflows/{e2e-label-manager,e2e-detox-pr}.yml`.

### 4.1 EAS Workflows (E2E com Maestro)

Parâmetros conferidos [V] em https://docs.expo.dev/eas/workflows/syntax/ e https://docs.expo.dev/eas/workflows/examples/e2e-tests/:

```yaml
# .eas/workflows/e2e-ios.yml
name: E2E iOS
on:
  pull_request:
    branches: ['*']
jobs:
  build_ios:
    type: build
    params:
      platform: ios
      profile: e2e-test        # eas.json: withoutCredentials: true, ios.simulator: true, android.buildType: apk
  maestro_ios:
    type: maestro
    needs: [build_ios]
    params:
      build_id: ${{ needs.build_ios.outputs.build_id }}
      flow_path: ['.maestro/']   # arquivo, diretório ou lista
      retries: 1                 # retry_failed_only é true por padrão
      record_screen: true        # o doc avisa que pode pesar no emulador
      include_tags: ['smoke']
```

- Noturno: `on: schedule: - cron: '0 4 * * *'`. Cron em GMT, roda só na branch padrão e é **só para plano pago** [V].
- Emulador Android precisa de `runs_on: linux-*-nested-virtualization`; simulador iOS precisa de `macos-*` [V].
- Para não rebuildar a cada PR: `fingerprint` → `get-build` (por `fingerprint_hash`) → `repack` (troca só o bundle JS) [V]. A sintaxe completa do `repack` não foi conferida [NV].
- `concurrency: { group: ..., cancel_in_progress: true }` cancela a execução velha do mesmo PR [V].

### 4.2 Custo (Expo pricing, 2026-12) [V]

Fonte: https://expo.dev/pricing

| Item | Valor |
|---|---|
| Plano Free | 60 min de CI/CD, **jobs Maestro não incluídos**, 1 job macOS por vez |
| Job Maestro (planos pagos) | US$ 0,05 por job + minutos |
| Minuto de VM | Linux medium US$ 0,018; Linux nested virt. US$ 0,020; macOS medium US$ 0,075; macOS large US$ 0,150 |
| Build em workflow | Android medium US$ 1, iOS medium US$ 2 |

Conta de exemplo [NV]: um E2E iOS por PR, com build medium (US$ 2) + 10 min de macOS medium (US$ 0,75) + job (US$ 0,05), dá ≈ US$ 2,80 por execução. Com fingerprint + repack, some o build quando o nativo não mudou. Por isso E2E completo fica no noturno e o PR roda só o smoke.

Jest, lint e tsc custam menos no GitHub Actions (`ubuntu-latest`) do que em VM EAS [NV]. Use EAS para build + Maestro.

---

## 5. Falhas de sistema distribuído no RN

Todos os casos marcados [L] rodaram no app do anexo, seção B (Jest 30 + RNTL 14 + MSW 3).

| Cenário | Como simular no Jest/MSW | Como simular no E2E | Status |
|---|---|---|---|
| Servidor lento / timeout | handler com `await delay('infinite')`; app com `AbortController` + `setTimeout`; teste com fake timers e `act(() => jest.advanceTimersByTimeAsync(3000))` | mock server com atraso [NV] | [L] |
| 5xx | `new HttpResponse(null, { status: 500 })` → a tela mostra erro amigável (`role="alert"`) | | [L] |
| Erro de rede / offline | `HttpResponse.error()` → o `fetch` rejeita | Android: `setAirplaneMode: enabled` (no iOS não tem efeito) [V]; iOS: derrubar o mock server [NV] | [L] |
| Resposta duplicada / toque duplo / retry | handler com contador + gate; tocar 2 vezes; esperar `calls === 1`; soltar o gate; conferir de novo. Do lado do servidor: idempotency key testada no backend [NV] | `doubleTapOn` [V] | [L] (removendo o guard, o teste falha com 2 chamadas) |
| Resposta atrasada fora de ordem | busca "a" presa no gate, busca "ab" responde; solta "a"; a tela continua com "ab". O app descarta resposta cujo id não é o mais recente | | [L] (removendo o descarte, o teste falha) |
| Contrato mudou (campo sumiu) | handler devolve `[{ id: '1' }]`; `z.array(Order).parse` lança; a tela mostra erro, não crash | | [L] |
| Offline → reconecta | handler troca de `HttpResponse.error()` para sucesso com `server.use(...)` no meio do teste; conferir que a fila envia uma vez só, na ordem | Android airplane on/off; `killApp` + `launchApp` no meio da fila [V comandos] | [NV] (não rodado) |
| App morto no meio da requisição | | `killApp` / `stopApp` + `launchApp` [V] | [NV] |
| Token expira no meio | 1ª chamada 401 → refresh 200 → repetição 200; afirmar 1 refresh só, mesmo com 3 chamadas paralelas | | [NV] |
| Relógio do aparelho errado / fuso | `jest.useFakeTimers({ now })`; rodar com `TZ=Asia/Tokyo`, `TZ=Pacific/Auckland` | Maestro `travel` existe, mas a doc é ambígua (relógio ou GPS) [V]. Não confie nele para fuso | [L] (Jest) |

---

## 6. Regra do bug: primeiro o teste que falha

- **[livro]** Ousterhout, *A Philosophy of Software Design*, 2ª ed., cap. 19 ("Software Trends", seção sobre TDD). Ele não defende TDD como método de desenvolvimento, mas recomenda que, ao corrigir um bug, se escreva **antes** um teste unitário que falha por causa do bug, e só então se corrija. Assim o teste prova a correção e protege contra regressão. Não conferido em página.
- **[V]** Fowler: "If a higher-level test spots an error and there's no lower-level test failing, you need to write a lower-level test." Bug achado em E2E ou em produção ganha teste na camada mais baixa que o reproduz. https://martinfowler.com/articles/practical-test-pyramid.html
- **Prática [L]:** depois de corrigir, desfaça a correção e rode de novo; o teste **tem** que falhar. Feito aqui duas vezes (seção 5).

---

## 9. Checklist: plano de teste para feature nova

Copie no PR e marque. Cada item cita a camada.

1. [ ] **Riscos da feature** em 3 linhas: dinheiro? dado do usuário? auth? offline? push? permissão? data/fuso?
2. [ ] **Lógica pura** extraída e testada no Jest, incluindo os limites (vazio, 0, negativo, lista grande, fuso diferente).
3. [ ] **Tela com RNTL + MSW**: os 4 estados (carregando, vazio, erro, sucesso) com queries por role, label ou texto; nenhum `testID` sem motivo.
4. [ ] **Falhas** (seção 5) que se aplicam: timeout, 5xx, offline, toque duplo, resposta atrasada, 401 com refresh.
5. [ ] **Contrato**: o payload novo ou alterado está no schema; as fixtures do MSW passam no schema; o servidor testa a mesma forma; nada quebra para versões antigas do app em produção.
6. [ ] **Navegação/deep link** (se tem rota nova): `renderRouter` com `initialUrl`.
7. [ ] **Acessibilidade**: controles novos com `role` e nome acessível (`toHaveAccessibleName`); estado (`disabled`, `checked`) exposto.
8. [ ] **E2E**: só se a feature entra num fluxo vital. Adicionar ou ajustar 1 flow Maestro com tag `smoke`; nada de sleep.
9. [ ] **Performance**: lista ou tela pesada ganha `.perf-test.tsx` no Reassure.
10. [ ] **Migração de banco local** (se mudou o schema): testada a partir de cada versão publicada.
11. [ ] **Prova**: rodou `--randomize` 3x; desfez a proteção principal e o teste falhou.
12. [ ] **CI**: o que roda no PR ficou abaixo do orçamento de tempo; o E2E novo entrou no smoke ou no noturno, de propósito.

---

## 10. Lacunas (não verificado)

- Pact em React Native/Jest com MSW ao mesmo tempo (porta do mock provider × interceptação): não testado.
- Testar migração de expo-sqlite no Jest exige um driver em Node; não foi conferido qual combina com a API do expo-sqlite.
- Chromatic e regressão visual para Storybook on-device: não conferido. O react-native-owl teve o último push em 15/01/2025 (sinal de pouca manutenção) [V GitHub].
- eslint-plugin-react-native-a11y: última versão publicada em 04/11/2024 [V npm]; usar com cautela.
- Detox no RN 0.86/0.88 (SDK 57/58): fora da faixa oficial; pode funcionar, mas não foi testado.
- O comando `travel` do Maestro: a doc mistura "relógio do sistema" com rota GPS.
- Sintaxe completa do `repack` e dos passos `run:` em job custom do EAS: não lida (página truncada).
