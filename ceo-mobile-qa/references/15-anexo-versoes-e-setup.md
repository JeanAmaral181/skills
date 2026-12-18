# Anexo da suíte de testes: versões, setup verificado e apps de referência

Detalhe datado de `15-suite-de-testes-automatizados.md`. Legendas [V], [L], [NV] e [livro] como lá.

---

## A. Versões (consultado em 2026-12-09)

Tabela datada: confira de novo antes de usar (`npm view <pacote> version`, changelog da Expo). Na data da consulta o SDK estável era o 58; o 57 ainda vale para quem não atualizou.

| Item | Valor | Fonte |
|---|---|---|
| Expo SDK 58 | lançado em 15/10/2026, RN 0.86 → **0.88**, Node 22.13+, 24.3+ ou 26+ (versões ímpares não são suportadas) [V] | https://expo.dev/changelog/sdk-58 |
| Expo SDK 57 | lançado em 30/06/2026, RN 0.85 → **0.86**, React 19.2 [V] | https://expo.dev/changelog/sdk-57 |
| `create-expo-app` hoje | expo ~58.1.2, react 19.3.0, react-native 0.88.2, typescript ~6.0.3 [L] | npm, rodado em 2026-12-09 |
| Doc de unit testing da Expo | cobre o SDK 58+: "jest-expo requer Jest 30"; `react-test-renderer` está deprecado (não suporta React 19+) [V] | https://docs.expo.dev/develop/unit-testing/ |
| jest-expo / jest | 58.0.16 / 30.5.2 [L] | npm |
| @testing-library/react-native (RNTL) | 14.1.1; peer `test-renderer ^1`, React ≥19, RN ≥0.78 [L] | npm + https://oss.callstack.com/react-native-testing-library/docs/start/migration-v14 |
| msw | **3.0.10** (major nova, Node ≥22); RN usa `@msw/react-native` 0.1.1 [V][L] | https://mswjs.io/docs/migrations/2.x-to-3.x |
| Maestro CLI | cli-2.13.0 (27/11/2026) [V] | GitHub releases mobile-dev-inc/Maestro |
| Detox | 20.51.x; suporte **oficial só para RN 0.77 a 0.84** [V] | https://wix.github.io/Detox/docs/introduction/environment-setup |
| Reassure | 1.6.1 [V] | npm |
| zod | 4.6.7 [V] | npm |
| @pact-foundation/pact | 17.1.4 [V] | npm |
| @storybook/react-native | 11.0.1 (01/12/2026) [V] | GitHub releases storybookjs/react-native |

**Diferença entre SDK 57 e 58 que importa para testes:** o `expo-router/testing-library` exige RNTL **14+** no SDK 58 e RNTL **13** no SDK 57 [V] (https://docs.expo.dev/router/reference/testing/).

---

## B. Setup inicial verificado (Expo SDK 58, 2026-12-09)

Rodado do zero com `npx create-expo-app@latest --template blank-typescript`, Node 24.19, npm 11.17. Resultado: **8 testes passando**, 20 execuções `--randomize` sem falha, com `TZ` em America/Sao_Paulo, Asia/Tokyo e Pacific/Auckland, e `tsc --noEmit` limpo [L].

### B.1 Pacotes

```sh
npx expo install jest-expo jest @types/jest @testing-library/react-native --dev
npm install -D msw          # 3.x (Node >= 22)
npx expo install zod        # se usar schema na borda
```

Versões resolvidas: jest-expo 58.0.16, jest 30.5.2, @types/jest 30.0.0, RNTL 14.1.1, test-renderer 1.3.x (entra pelo jest-expo e pelo RNTL), msw 3.0.10, zod 4.6.7 [L].

Não instale `react-test-renderer`: está deprecado [V].

### B.2 `jest.config.js`

```js
// Nos testes, usa o fetch do React Native em vez de expo/fetch, para o MSW interceptar.
process.env.EXPO_PUBLIC_USE_RN_FETCH = '1';

/** @type {import('jest').Config} */
module.exports = {
  preset: 'jest-expo',
  setupFilesAfterEnv: ['<rootDir>/jest.setup.ts'],
};
```

### B.3 `jest.setup.ts` e `src/test/server.ts`

```ts
// jest.setup.ts
import { server } from './src/test/server';
beforeAll(() => server.listen({ onUnhandledFrame: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

// src/test/server.ts
import { setupServer } from 'msw/node';
export const server = setupServer();
```

### B.4 `package.json` e `tsconfig.json`

- `package.json`: `"scripts": { "test": "NODE_OPTIONS=--experimental-vm-modules jest" }`. No Windows a sintaxe de variável de ambiente é outra [NV].
- `tsconfig.json`: `"compilerOptions": { "types": ["jest"] }`, conforme o doc da Expo [V][L].

### B.5 Duas pegadinhas achadas rodando (não estão na doc do MSW nem da Expo)

1. **MSW 3 no Jest falha com `Must use import to load ES Module: .../msw/lib/node/index.js`** [L]. Correção que funcionou: `NODE_OPTIONS=--experimental-vm-modules`. O Expensify usa a mesma flag nos scripts de teste [V].
2. **Com jest-expo 58, o `fetch` global é o `expo/fetch` (stub)** [L]. Sintoma: o MSW devolve um `FetchResponse` com `status` undefined e `ok` false, e o app mostra erro em todo teste. Correção: `EXPO_PUBLIC_USE_RN_FETCH=1`, uma flag documentada pela Expo que mantém o fetch do RN como global [V] (https://docs.expo.dev/versions/v57.0.0/sdk/expo/). Ela foi posta no `jest.config.js`, então só vale nos testes. O custo é que o fetch testado é o do RN, não o `expo/fetch`. Se o código importar `expo/fetch` explicitamente, o MSW provavelmente não intercepta [NV].

### B.6 Teste-modelo (rodou) [L]

```tsx
import { http, HttpResponse, delay } from 'msw';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import { server } from '../test/server';
import { OrdersScreen } from '../OrdersScreen';

test('timeout: servidor nunca responde, app mostra erro sem sleep real', async () => {
  jest.useFakeTimers();
  server.use(http.get('https://api.test/orders', async () => { await delay('infinite'); return HttpResponse.json([]); }));
  const user = userEvent.setup({ advanceTimers: jest.advanceTimersByTime });
  await render(<OrdersScreen baseUrl="https://api.test" />);
  await user.press(screen.getByRole('button', { name: 'Carregar pedidos' }));
  await act(() => jest.advanceTimersByTimeAsync(3000));
  expect(await screen.findByRole('alert')).toBeOnTheScreen();
  jest.useRealTimers();
});

test('toque duplo não dispara duas requisições', async () => {
  let calls = 0;
  let release!: () => void;
  const gate = new Promise<void>((r) => (release = r));
  server.use(http.get('https://api.test/orders', async () => { calls++; await gate; return HttpResponse.json([]); }));
  const user = userEvent.setup();
  await render(<OrdersScreen baseUrl="https://api.test" />);
  const button = screen.getByRole('button', { name: 'Carregar pedidos' });
  await user.press(button);
  await user.press(button);
  await waitFor(() => expect(calls).toBe(1));
  release();
  await waitFor(() => expect(button).toBeEnabled());
  expect(calls).toBe(1);
});
```

### B.7 Migração do RNTL 13 para 14 [V]

- `render`, `fireEvent`, `act`, `renderHook`, `rerender` e `unmount` passam a ser **assíncronos** (`await`).
- Saíram `update`, `UNSAFE_root`, `UNSAFE_getByType`/`ByProps`, `concurrentRoot`, `createNodeMock`, `renderAsync` e `fireEventAsync`.
- Codemods: `npx codemod@latest rntl-v14-update-deps --target .` e `npx codemod@latest rntl-v14-async-functions --target ./src`.

Fonte: https://oss.callstack.com/react-native-testing-library/docs/start/migration-v14

### B.8 Maestro local e no EAS

- `.maestro/*.yml` + perfil `e2e-test` no `eas.json` (`15`, seção 4.1) [V].
- Fixe a versão do Maestro no CI, como o Bluesky faz [V].
- Para rodar o app em E2E com MSW dentro dele: `@msw/react-native` (`network.configure({ handlers })` + `network.enable()` só em `__DEV__`, importado antes de `msw`, sem polyfills) [V] (https://mswjs.io/docs/integrations/react-native). Alternativa usada pelo Bluesky: um servidor de teste real local [V].

---

## C. Como apps grandes testam (repos lidos em 2026-12)

| App | Unit/integração | E2E | Perf | Detalhe útil | Fonte |
|---|---|---|---|---|---|
| Bluesky (expo 58.0.23, RN 0.88.1) | jest 30.5 + jest-expo 58 + RNTL 13.2 + `@react-native/jest-preset`; Jest sharded em todo PR | Maestro (`__e2e__/flows`), **noturno**, iOS 27 / iPhone 17, Maestro 2.10.0 fixado com sha256 | Maestro + Flashlight (`perf:test:measure`) | E2E contra mock server próprio (`e2e:mock-server`, `dev-env`); typecheck separado para ios, android e web | https://github.com/bluesky-social/social-app |
| Expensify (RN 0.88.1) | jest 30.5 + jest-expo 58 + RNTL 13.2; `TZ=utc`; 16 shards; `--changedSince` no PR; pastas `tests/ui`, `tests/actions`, `tests/navigation` | nenhum script de E2E no package.json | Reassure em todo PR com baseline em cache | comentário no CI: 16 shards de 4 vCPU custam ~14% menos que 8 de 8 vCPU | https://github.com/Expensify/App |
| Mattermost (expo 55, RN 0.83.9) | jest 29.7 + jest-expo 55 + RNTL 13.3 + **nock** | **Detox e Maestro**, contra servidores de teste provisionados por execução; dispara por label; draft não roda; filtro de path | | workflow de "flake verify" (PR × main, N repetições, sem retry) | https://github.com/mattermost/mattermost-mobile |

Leitura [NV]: os três grandes ainda estão no RNTL 13. O v14 é recente (jun/2026) e só é obrigatório para `expo-router/testing-library` no SDK 58.
