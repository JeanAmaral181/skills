# Tokens e temas em React Native: arquitetura e biblioteca

Escolher a lib de estilo é a decisão menor. A maior é ter três camadas de token e um único ponto onde o tema muda. `modo-escuro.md` usa esta arquitetura, `sistema-de-motion.md` define os tokens de motion e `data/ui-libraries.csv` tem as versões de outubro.

## Quando usar / quando não

Usar a arquitetura completa (primitivo → semântico → componente):
- app com 2 temas ou mais (claro, escuro, contraste, marca branca);
- mais de uma pessoa mexendo em UI;
- design vindo do Figma com variáveis.

Não exagerar:
- **Protótipo ou app de 5 telas:** semântico + `StyleSheet` basta. Pular direto do primitivo para o componente (`blue500` no botão) é o que quebra o escuro depois.
- **Token de componente só quando o componente tem variação real** (botão primary e secondary). Não crie `card.title.color` que só repete `text.primary`.

## As três camadas

| Camada | Exemplo | Quem consome | Muda por tema? |
|---|---|---|---|
| Primitivo | `neutral.6`, `brand.40`, `brand.80`, `space.4 = 16`, `radius.lg = 16`, `duration.250` | só a camada semântica | não |
| Semântico | `bg.base`, `bg.elevated`, `surface.container.high`, `text.primary`, `text.secondary`, `accent`, `onAccent`, `border.subtle`, `scrim`, `motion.spatial` | componentes e telas | **sim**: é aqui que claro, escuro e contraste trocam |
| Componente | `button.primary.bg = accent`, `tabBar.icon.selected = accent`, `chip.selected.bg` | só o próprio componente | herda |

Regras:
- **Nomeie pelo papel, não pela aparência:** `text.secondary`, não `gray600`.
- **Cada semântico tem valor para light, dark, lightContrast e darkContrast.** Contraste pode herdar no começo, mas a chave existe.
- **Os papéis do M3 servem de nomenclatura no Android:** `surface`, `surfaceContainer*`, `onSurface`, `primary`, `onPrimary`, `outlineVariant`. Assim `useMaterialColors()` do `@expo/ui` encaixa sem tradução.
- **No iOS, semânticos que têm equivalente no sistema** podem apontar para `PlatformColor('label' | 'systemBackground' | ...)`. Isso dá base/elevated e alto contraste de graça. Não dá para interpolar em animação de cor `[inferido]`.
- **Formato de troca com design:** DTCG (W3C Community Group, versão publicada 2025.10).
  - Arquivo `.tokens.json`, com `$value`, `$type` e alias `{grupo.token}`.
  - Gere TS com Style Dictionary 5.8, que diz ser "forward-compatible" com o spec.

```jsonc
// tokens/semantic.dark.tokens.json (DTCG)
{ "text": { "primary": { "$type": "color", "$value": "{neutral.90}" } },
  "accent": { "$type": "color", "$value": "{brand.80}" },
  "surface": { "container": { "high": { "$type": "color", "$value": "{neutral.17}" } } } }
```

## Bibliotecas (npm em 2026-12-09)

Desde o RN 0.82 só existe a New Architecture. O Unistyles 3 depende dela (Fabric). As outras são JS e não têm requisito próprio `[inferido]`.

| Lib | Versão | Tema e escuro | Re-render ao trocar tema | Expo Go | Quando |
|---|---|---|---|---|---|
| `StyleSheet` + Context | RN | `useTheme()` + `StyleSheet.create` por tema (memo) | todos os consumidores | sim | app pequeno, zero dependência |
| Unistyles 3 | 3.9.1 | `StyleSheet.configure({ themes, settings: { adaptiveThemes: true } })`, `UnistylesRuntime.setTheme` / `setAdaptiveThemes` | **nenhum**: o estado vive em C++ e atualiza o shadow tree. `useUnistyles` re-renderiza e a doc desaconselha | **não** (código nativo, Nitro) | performance com API de `StyleSheet`. Exige RN ≥ 0.85, então serve no SDK 57 e no 58 |
| NativeWind 4 | 4.2.7 (Tailwind 3) | variante `dark:`, `colorScheme.set()`, `vars()` | `[não verificado]` | `[não verificado]` | time que já pensa em Tailwind |
| NativeWind 5 | 5.0.0-rc.2 (Tailwind ≥ 4.1.11, `react-native-css` 4.0.0-rc.1) | `[não verificado na doc v5]` | `[não verificado]` | `[não verificado]` | só em projeto novo que aceita RC |
| Tamagui 3 | 3.3.3 (3.0.0 saiu em 10/10/2026) | temas aninhados e compilador | `[não verificado]` | `[não verificado]` | app que também roda na web e quer design system completo. Complexidade alta |
| Restyle | 2.4.5 (19/03/2025) | tema tipado em props | todos | sim | **só legado**: sem release há ~21 meses |
| `@expo/ui` (Compose) | 58.1.1 | `<Host seedColor colorScheme colorOverrides>`, `useMaterialColors()` | n/a | sim | ler a paleta M3 e a cor dinâmica no Android |

Decisão em 1 linha:
- **Unistyles 3** se a prioridade é performance e você usa dev build.
- **NativeWind 4** se o time vem do Tailwind.
- **Tamagui** se a web é alvo de verdade.
- **`StyleSheet` + Context** se o app é pequeno.

Em qualquer caso, os tokens moram fora da lib (TS gerado), para a lib ser trocável.

## Receita: tokens tipados + Unistyles 3 com tema adaptativo e contraste

```ts
// theme/tokens.ts (gerado ou escrito à mão; primitivos não saem deste arquivo)
const p = { neutral: { 6: '#141218', 10: '#1D1B20', 17: '#2B2930', 90: '#E6E0E9', 98: '#FEF7FF' },
            brand: { 40: '#6750A4', 80: '#D0BCFF' } }; // exemplo: baseline M3. Troque pela marca
const base = { space: (n: number) => n * 4, radius: { md: 12, lg: 16, pill: 999 } };

export const light = { ...base, color: { bg: p.neutral[98], surfaceHigh: '#ECE6F0', text: p.neutral[10], accent: p.brand[40], onAccent: '#FFFFFF' } };
export const dark  = { ...base, color: { bg: p.neutral[6], surfaceHigh: p.neutral[17], text: p.neutral[90], accent: p.brand[80], onAccent: '#381E72' } };
```

```ts
// theme/unistyles.ts: chamar ANTES de qualquer StyleSheet.create
import { StyleSheet } from 'react-native-unistyles';
import { light, dark } from './tokens';

type AppThemes = { light: typeof light; dark: typeof dark };
declare module 'react-native-unistyles' { export interface UnistylesThemes extends AppThemes {} }

StyleSheet.configure({ themes: { light, dark }, settings: { adaptiveThemes: true } }); // não combine com initialTheme
```

```tsx
// qualquer componente: sem hook, sem re-render ao trocar o tema
import { StyleSheet } from 'react-native-unistyles';
const styles = StyleSheet.create((t) => ({
  card: { backgroundColor: t.color.surfaceHigh, borderRadius: t.radius.lg, padding: t.space(4) },
  title: { color: t.color.text },
}));
```

Os hex acima são ilustrativos `[estimado a partir dos tons M3; gere os seus com o seed da marca]`. Meça cada par texto/fundo com `scripts/contrast.py`.

## Checklist da proposta de tela

- [ ] Nenhum hex, número de espaçamento ou duração solto na tela: só tokens semânticos ou de componente.
- [ ] Todo token novo pedido pela tela vem listado com o valor nos 2 temas (e no contraste, se houver).
- [ ] O token de componente só existe quando há variação real.
- [ ] A troca de tema não re-renderiza a árvore inteira (Unistyles), ou o custo é aceito e declarado (Context).
- [ ] Paridade: os mesmos papéis semânticos no iOS e no Android. Os valores podem diferir (M3 no Android).
- [ ] A lib escolhida roda no fluxo do time (Expo Go ou dev build) e no SDK do projeto.

## Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| O escuro "quase funciona" e sobra card branco | componente usando primitivo (`white`, `neutral98`) | Lint ou grep de primitivos fora de `theme/`, e trocar pelo semântico |
| Erro ao configurar o Unistyles | `initialTheme` junto com `adaptiveThemes: true` (mutuamente exclusivos) | Escolha um. Override do usuário: `setAdaptiveThemes(false)` + `setTheme` |
| O app não abre no Expo Go depois de adotar o Unistyles | código nativo (Nitro) | Dev build. Fixe a versão de `react-native-nitro-modules` (a doc pede) |
| `StyleSheet.create` sem tema no Unistyles | `configure` importado depois dos estilos | Importe `theme/unistyles.ts` primeiro no entry |
| Trocar o tema trava a lista | Context no topo re-renderiza tudo | `memo` nos itens, ou uma lib sem re-render |
| Figma e código divergem | tokens copiados à mão | Um JSON DTCG como fonte e a geração por script no CI |
| Tema de contraste "esquecido" | chave inexistente | A chave existe desde o dia 1, mesmo herdando |

## Repos de referência (verificados em 2026-12)

- Bluesky ALF (`tokens.ts`, `atoms.ts`, `themes.ts`): tokens + átomos + 3 temas. https://github.com/bluesky-social/social-app/tree/main/src/alf
- Unistyles `apps/expo-example`: https://github.com/jpudysz/react-native-unistyles/tree/main/apps
- Obytes template (NativeWind, `global.css`, `use-selected-theme.tsx`): https://github.com/obytes/react-native-template-obytes
- Ignite (tema em Context, `colors.ts` e `colorsDark.ts`): https://github.com/infinitered/ignite/tree/master/boilerplate/app/theme
- Tamagui starter: https://github.com/tamagui/starter-free
- ExpoUITV (Expo UI em mobile e TV): https://github.com/react-native-tvos/ExpoUITV

## Fontes (consultado em 2026-12)

- Design Tokens Format Module (DTCG): https://www.designtokens.org/tr/drafts/format/
- Style Dictionary e DTCG: https://styledictionary.com/info/tokens/
- Unistyles 3 (getting started, configuration, theming): https://www.unistyl.es/ (fonte em `apps/docs/src/content/docs/v3/` do repo jpudysz/react-native-unistyles)
- NativeWind dark mode (v4): https://www.nativewind.dev/docs/core-concepts/dark-mode
- Tamagui: https://tamagui.dev ; README: https://github.com/tamagui/tamagui
- Restyle: https://github.com/Shopify/restyle
- Expo UI Material Colors: https://docs.expo.dev/versions/latest/sdk/ui/jetpack-compose/colors/
- Material Components Android, papéis de cor: https://github.com/material-components/material-components-android/blob/master/docs/theming/Color.md
- RN 0.82, New Architecture only: https://reactnative.dev/blog/2025/10/08/react-native-0.82
- Versões e peers: `npm view <pacote> dist-tags peerDependencies time` em 2026-12-09
