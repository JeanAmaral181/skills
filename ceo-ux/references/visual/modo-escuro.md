# Modo escuro em Expo / React Native

O escuro não é o claro invertido. A HIG diz que as cores do escuro "aren't necessarily inversions", que os fundos são mais apagados e o texto mais brilhante. Este arquivo complementa `tokens-e-temas.md`, que traz a arquitetura dos tokens.

## Quando usar / quando não

Usar:
- **Sempre, claro e escuro.** A HIG diz que as pessoas esperam que todo app respeite a preferência do sistema, inclusive a troca automática no meio do uso.
- **Só escuro** em app de mídia imersiva (a HIG cita o Stocks). É decisão de produto, não atalho.

Não fazer:
- **Toggle de tema logo na home ou no onboarding.** Aqui a HIG e o Android divergem:
  - Apple: "Avoid offering an app-specific appearance setting".
  - Android: oferecer Claro, Escuro e Padrão do sistema, com o padrão do sistema como recomendado.
  - **Decisão:** padrão = sistema. Override só em Ajustes, com 3 opções.
- **Inverter a paleta automaticamente,** nem deixar o Force Dark do Android decidir. Ele só atua em tema claro com `forceDarkAllowed` e não atua em `DayNight`.

## Decisões

| Tema | iOS | Android (M3) | Regra para a proposta |
|---|---|---|---|
| Fundo base | `PlatformColor('systemBackground')` | `surface`/`background` = tom neutro 6 (cinza muito escuro, não preto) | No Material, o cinza deixa a sombra visível e cansa menos com texto claro. Preto puro só em app de mídia ou OLED-first, e aí a elevação passa a ser só por superfície mais clara |
| Elevação | base e elevated: o sistema troca sozinho em sheet e popover se você usar a cor do sistema | `surfaceContainerLowest` → `Low` → `surfaceContainer` → `High` → `Highest` (tons 4, 10, 12, 17, 22) | Mais alto = mais claro. Sombra não serve como elevação no escuro |
| Cor de marca | variante clara e escura no token, mais uma de alto contraste | `primary` no claro é o tom 40; no escuro, o tom 80 (mais claro e menos saturado) | Nunca reuse o hex do claro. Suba o tom e meça 4,5:1 sobre a superfície |
| Texto | labels do sistema (primary a quaternary) | `onSurface` (tom 90), `onSurfaceVariant` | Mínimo 4,5:1. A HIG pede 7:1 em texto pequeno com cor custom |
| Imagem com fundo branco | escureça levemente para não "brilhar" (HIG) | igual | Asset com variante escura quando houver ilustração |
| Ícone e ilustração | SF Symbols se adaptam. Ícone custom pode precisar de contorno no escuro (HIG) | Material Symbols | Liste os assets que precisam de variante |
| Alto contraste | `DynamicColorIOS({ light, dark, highContrastLight, highContrastDark })` | `AccessibilityInfo.isHighTextContrastEnabled()` | Tema de contraste é um tema a mais, não um ajuste (Expensify tem `light-contrast` e `dark-contrast`) |
| Status bar | `<StatusBar style="auto" />` (`expo-status-bar`): segue o esquema do app | igual (edge-to-edge) | Nunca fixe `light` ou `dark` em tela que muda de tema |

## Receita: preferência do usuário + sistema + navegação nativa

`app.json`: `"userInterfaceStyle": "automatic"`. No Android em dev build, instale `expo-system-ui`. Sem ele, a chave é ignorada e o terminal avisa.

```tsx
// theme/scheme.ts
import { Appearance } from 'react-native';
export type ThemePref = 'system' | 'light' | 'dark';

// RN 0.88 (SDK 58): 'auto' remove o override. RN 0.86 (SDK 57): use 'unspecified' (deprecated no 0.88).
export function applyThemePref(pref: ThemePref) {
  Appearance.setColorScheme(pref === 'system' ? 'auto' : pref);
}
```

```tsx
// app/_layout.tsx
import { useColorScheme } from 'react-native';
import { ThemeProvider, DarkTheme, DefaultTheme, Stack } from 'expo-router'; // SDK 56+
import { StatusBar } from 'expo-status-bar';

export default function RootLayout() {
  const scheme = useColorScheme(); // já reflete o override de setColorScheme
  return (
    <ThemeProvider value={scheme === 'dark' ? DarkTheme : DefaultTheme}>
      <Stack />
      <StatusBar style="auto" />
    </ThemeProvider>
  );
}
```

Por que `Appearance.setColorScheme` e não só um contexto JS: o override vale para o app inteiro no nativo, então alertas, pickers, teclado, `PlatformColor` e `DynamicColorIOS` acompanham. Persista a escolha (AsyncStorage, MMKV) e aplique antes do primeiro render. Exceções:
- No iOS 26+ a tab bar nativa não segue um esquema que só existe em JS (doc do Expo).
- `GlassView` tem `colorScheme` para forçar `light` ou `dark`.

## Testar os dois temas

- **iOS:**
  - `xcrun simctl ui <UDID> appearance dark|light`.
  - Contraste: `xcrun simctl ui <UDID> increase_contrast enabled` (`18-ferramentas-apple-e-design.md`).
  - Combine Increase Contrast e Reduce Transparency: a HIG avisa que texto escuro em fundo escuro piora com eles.
- **Android:** Configurações > Tela > Tema escuro, ou o bloco nas configurações rápidas. Via adb: `adb shell cmd uimode night yes|no` `[não verificado na doc oficial]`.
- **Cobertura mínima de prints por tela:** claro, escuro, escuro + alto contraste, escuro + fonte máxima.
- **Grep de cor fixa:** `rg -n "#[0-9a-fA-F]{3,8}\b|rgba?\(" src/ --glob '!**/theme/**'`. Toda cor fora da pasta de tema é suspeita.

## Checklist da proposta de tela

- [ ] Toda cor da tela vem de token semântico. Nenhum hex no componente.
- [ ] Os níveis de superfície estão declarados (base, card, sheet, popover) e sobem de tom no escuro.
- [ ] A cor de marca no escuro tem valor próprio e contraste medido sobre a superfície onde aparece.
- [ ] Imagens e ilustrações: a lista de assets com variante escura, ou o tratamento (escurecer, contorno).
- [ ] Status bar em `auto`. Sem flash branco na abertura: a cor de fundo raiz bate com o tema.
- [ ] Prints de claro e escuro, e escuro com alto contraste.
- [ ] A preferência do usuário, se existir, tem 3 opções (sistema, claro, escuro) e fica em Ajustes.

## Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| `useColorScheme()` sempre `light` | `userInterfaceStyle` não está `automatic`, ou falta `expo-system-ui` no Android em dev build | Configure e gere build de novo (a chave não muda em runtime) |
| A sheet ou o popover no escuro não se destaca do fundo | hex fixo no fundo: perde a troca base → elevated do iOS | `PlatformColor('systemBackground')` / `secondarySystemBackground`, ou um token "elevated" mais claro |
| Card some no escuro | elevação só por sombra | Superfície um tom acima e borda `outlineVariant` ou separador |
| Cor de marca vibrando ou ilegível no escuro | mesmo hex do claro, saturado | Tom mais claro e menos croma, contraste medido |
| Foto ou logo com fundo branco "acendendo" | asset com fundo branco | Escurecer de leve, fundo transparente ou variante escura |
| A tab bar do iOS 26 fica clara com o app escuro | esquema só em JS | Conteúdo escuro atrás da barra e `ThemeProvider` (`liquid-glass.md`) |
| Texto da status bar some | `style` fixo | `style="auto"` |
| Override do tema não volta para o sistema | `setColorScheme(null)` ou valor errado para a versão do RN | `'auto'` no RN 0.88, `'unspecified'` no 0.86 |
| Cor com alpha em template (`${cor}18`) some no escuro | alpha calculado para fundo claro | Token próprio por tema (`19-navegacao-e-densidade.md`) |

## Repos de referência (verificados em 2026-12)

- Bluesky `src/alf/themes.ts`: três temas (light, dim, dark) a partir de paletas. https://github.com/bluesky-social/social-app/tree/main/src/alf
- Expensify `src/styles/theme/themes/`: `light`, `dark`, `light-contrast` e `dark-contrast`. https://github.com/Expensify/App/tree/main/src/styles/theme/themes
- Ignite `boilerplate/app/theme/` (`colors.ts`, `colorsDark.ts`, `context.tsx`): https://github.com/infinitered/ignite/tree/master/boilerplate/app/theme

## Fontes (consultado em 2026-12)

- HIG Dark Mode (base e elevated, 4,5:1 e 7:1, imagens, sem setting próprio): https://developer.apple.com/design/human-interface-guidelines/dark-mode
- HIG Color: https://developer.apple.com/design/human-interface-guidelines/color
- Android Dark theme (Force Dark, opções Claro, Escuro e Padrão do sistema): https://developer.android.com/develop/ui/views/theming/darktheme
- Material Components Android Color e Dark (tons dos papéis, cinza em vez de preto): https://github.com/material-components/material-components-android/blob/master/docs/theming/Color.md ; https://github.com/material-components/material-components-android/blob/master/docs/theming/Dark.md
- RN Appearance (`'auto'`; `'unspecified'` deprecated): https://reactnative.dev/docs/appearance ; tipos conferidos em `react-native@0.86.3` e `@0.88.2` (`Libraries/Utilities/Appearance.d.ts`)
- RN DynamicColorIOS: https://reactnative.dev/docs/dynamiccolorios ; PlatformColor: https://reactnative.dev/docs/platformcolor ; AccessibilityInfo: https://reactnative.dev/docs/accessibilityinfo
- Expo Color themes (`userInterfaceStyle`, `expo-system-ui`): https://docs.expo.dev/develop/user-interface/color-themes/
- expo-status-bar (`style: 'auto' | 'inverted' | 'light' | 'dark'`): https://docs.expo.dev/versions/latest/sdk/status-bar/
- Expo Native tabs, Common problems (ThemeProvider, tab bar no iOS 26): https://docs.expo.dev/router/advanced/native-tabs/
