# Liquid Glass em Expo / React Native

Estado em 2026-12-09 [fonte: `bundledNativeModules.json` dos branches sdk-57 e sdk-58 do expo/expo; npm]:
- **iOS 27** é o iOS atual (Xcode 27). iOS 26 ainda é a base de quem não atualizou.
- **Expo SDK 58** (lançado em 15/10/2026, segundo o changelog da Expo): RN 0.88.2, `expo-router` ~58.0.35, `expo-glass-effect` ~58.0.6, `@expo/ui` ~58.1.1, `react-native-screens` ~4.31.
- **SDK 57**: RN 0.86.3, `expo-glass-effect` ~57.0.5. SDK 59 está em `next` (RN 0.89).

## Quando usar / quando não

Usar:
- Só na camada funcional, por cima do conteúdo: tab bar, header, toolbar, sheet, botão ou pílula flutuante. A HIG diz: "Don't use Liquid Glass in the content layer".
- Em controle custom, no máximo 1 ou 2 por tela, os mais importantes ("Limit these effects to the most important functional elements").
- `clear` só sobre mídia rica (foto, vídeo, mapa). Com conteúdo claro por baixo, a Apple sugere uma camada escura de 35% atrás do vidro.

Não usar:
- Em card, célula de lista, fundo de tela ou banner. No conteúdo, use os materiais padrão (`vidro-e-blur.md`) ou superfície sólida.
- Vidro sobre vidro, ou controles de vidro empilhados.
- Cor em vários controles. A cor vai no fundo da ação primária (como `glassProminent`), não no ícone nem no texto.
- Bloco de texto longo sobre `clear`.

## Decisões

| Preciso de | Em Expo | Nota verificada |
|---|---|---|
| Tab bar | `NativeTabs` de `expo-router/native-tabs` (SDK 58). No SDK 54 a 57: `expo-router/unstable-native-tabs` | iOS 26+ deriva o fundo do conteúdo. `backgroundColor`, `blurEffect`, `shadowColor` e `disableTransparentOnScrollEdge` só valem no iOS 18 ou anterior |
| Header e botões do header | Stack nativo + `Stack.Toolbar` (iOS desde SDK 55, Android desde SDK 56) | Glass por padrão no iOS 26. Não dá para desligar por tela |
| Sheet | `presentation: 'formSheet'` + `sheetAllowedDetents` | A sheet recua das bordas e fica mais opaca ao expandir (Apple) |
| Mini player acima da tab bar | `NativeTabs.BottomAccessory` (SDK 55+) + `usePlacement()` | Renderiza 2 instâncias (regular e inline): o estado fica fora do componente |
| Aba de busca separada | `NativeTabs.Trigger role="search"` | SDK 58: ativa o campo ao selecionar (iOS 26.1+). Para não ativar: `disableAutomaticSearchActivation` |
| Tab bar que encolhe ao rolar | `<NativeTabs minimizeBehavior="onScrollDown">` | Não funciona com `FlatList` (limitação documentada) |
| Ação de destaque na tab bar | `prominent` no Trigger (SDK 58, Xcode 27, efeito só no iOS 27+) | Só 1 por app |
| Abas viram sidebar | `preferredPlacement="sidebar"` (SDK 58, Xcode 27, iOS 27+) | |
| Botão ou pílula flutuante custom | `GlassView` (`expo-glass-effect`) ou `@expo/ui/swift-ui` com o modifier `glassEffect` / `buttonStyle('glass' \| 'glassProminent')` | `@expo/ui` exige `<Host>` |
| Vidros que se fundem (morph) | `GlassContainer spacing={n}`, ou `GlassEffectContainer` + `glassEffectId` do `@expo/ui` | |
| Card que vira detalhe | `Link.AppleZoom` / `Link.AppleZoomTarget` | Alpha, só iOS (18+), SDK 55+ |
| Projeto sem Expo | `@callstack/liquid-glass` 0.8.2: `LiquidGlassView`, `LiquidGlassContainerView`, `isLiquidGlassSupported` (constante, não função) | RN 0.80+, Xcode 26+, **não roda no Expo Go** |

API do `expo-glass-effect` 58.0.6, conferida no `.d.ts`:
- **`GlassView`**:
  - `glassEffectStyle`: `'regular'` (padrão), `'clear'`, `'none'` ou `{ style, animate, animationDuration }` (em segundos).
  - `tintColor`.
  - `isInteractive` (padrão `false`).
  - `colorScheme`: `'auto' | 'light' | 'dark'`, para quando o app tem tema próprio.
- **`GlassContainer`**: `spacing`.
- **`isLiquidGlassAvailable()`**: confere sistema, compilador e a chave `UIDesignRequiresCompatibility`.
- **`isGlassEffectAPIAvailable()`**: checagem em runtime. Algumas betas do iOS 26 não tinham a API e o app crashava (expo/expo#40911).
- Fora do iOS 26 o componente vira `View`.

Expo Go: `expo-glass-effect`, `@expo/ui` e `NativeTabs` aparecem com `expo-go` nas plataformas da doc. `@callstack/liquid-glass` e o opt-out por `UIDesignRequiresCompatibility` exigem dev build.

## iOS 27: o que muda para quem desenha

- **Sem opt-out.** A Apple diz que `UIDesignRequiresCompatibility` é ignorado ao compilar para iOS 27 ou maior. A doc do Expo diz o mesmo para os headers. A alternativa ao header de vidro é o `expo-router/js-stack`, que perde a stack nativa.
- **Slider do usuário** que vai de "ultra clear" a "tinted". O iOS 27 também difunde melhor o fundo e adiciona borda escura e brilho especular [fonte: MacRumors, 10/06/2026; não achei a página da Apple sobre o slider].
- **Consequência:** não desenhe contando com um nível de transparência. Valide os dois extremos: o vidro opaco (o texto continua lá?) e o ultra clear sobre o conteúdo mais carregado que rola por baixo.
- **Scroll edge effect:** as toolbars padrão ganham uma faixa uniforme quando o conteúdo rola por baixo (MacRumors). Em barra custom no `@expo/ui`, use o modifier `scrollEdgeEffectStyle('soft' | 'hard', edge)`.

## Receita: superfície flutuante com fallback honesto

```tsx
import { Platform, StyleSheet, View, type ColorValue } from 'react-native';
import { GlassView, isGlassEffectAPIAvailable, isLiquidGlassAvailable } from 'expo-glass-effect';

// Calcule uma vez: são checagens síncronas e estáveis durante a sessão.
const CAN_GLASS = Platform.OS === 'ios' && isLiquidGlassAvailable() && isGlassEffectAPIAvailable();

type Props = { children: React.ReactNode; solid: ColorValue }; // solid = token tonal (tokens-e-temas.md)

export function FloatingBar({ children, solid }: Props) {
  if (CAN_GLASS) {
    return <GlassView isInteractive style={s.bar}>{children}</GlassView>;
  }
  // iOS < 26 e Android: superfície sólida. Nada de blur imitando vidro (vidro-e-blur.md).
  return <View style={[s.bar, { backgroundColor: solid }]}>{children}</View>;
}

const s = StyleSheet.create({
  bar: { height: 56, borderRadius: 28, paddingHorizontal: 16, flexDirection: 'row', alignItems: 'center', gap: 12 },
});
```

Ícones da tab bar que se adaptam ao vidro claro ou escuro, como na doc do Expo:

```tsx
import { DynamicColorIOS } from 'react-native';

const label = DynamicColorIOS({ light: '#000', dark: '#fff' });
// <NativeTabs labelStyle={{ color: label }} tintColor={DynamicColorIOS({ light: brand, dark: brandDark })}>
```

Para aparecer e sumir: anime `glassEffectStyle={{ style: on ? 'regular' : 'none', animate: true }}`, nunca a `opacity`. Para animar opacidade mesmo assim, siga o workaround da doc: um wrapper com Reanimated e a troca para `'none'` abaixo de 0.02 (iOS 26.1+).

## Checklist da proposta de tela

- [ ] Cada vidro nomeado e na camada de navegação ou controle. Nenhum em item de lista.
- [ ] No máximo 2 vidros custom na tela e nenhum vidro sobre vidro.
- [ ] `regular` ou `clear` justificado. `clear` só sobre mídia, com camada escura se a mídia for clara.
- [ ] Contraste de texto e ícone medido contra o pior fundo que passa por baixo, e o estado de repouso (topo da tela) legível sem depender do scroll (`scripts/contrast.py`).
- [ ] Cor só na ação primária. Ícones e rótulos da tab com `DynamicColorIOS` ou `PlatformColor`.
- [ ] Testado com Reduce Transparency, Increase Contrast, Reduce Motion, claro e escuro, e o slider do iOS 27 nos dois extremos.
- [ ] Fallback declarado para iOS < 26 e para Android (M3: superfície tonal, `vidro-e-blur.md`).
- [ ] Alvos de 44 pt ou mais. Controles não somem nem trocam de lugar conforme o contexto (crítica da NN/g ao iOS 26).
- [ ] Nenhuma `opacity` < 1 no `GlassView` nem nos pais.

## Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| O vidro some ou fica chapado durante um fade | `opacity` < 1 no `GlassView` ou num pai (a Apple não recomenda alpha < 1) | `glassEffectStyle` com `animate`, ou o workaround do wrapper com `'none'` |
| A tab bar não escurece no tema escuro do app | No iOS 26+ a tab bar deriva o fundo do conteúdo, e `Appearance.setColorScheme` não muda isso | Deixe escuro o conteúdo atrás da tab bar e use o `ThemeProvider` |
| Flash branco ao trocar de aba, ou botão do header piscando no escuro | O tema padrão branco não bate com o sistema | `ThemeProvider` com `DarkTheme`/`DefaultTheme` (exportados de `expo-router` desde o SDK 56) |
| A tab bar fica transparente o tempo todo | `ScrollView` não é o primeiro filho, ou a tela usa `FlatList` | `ScrollView` como primeiro filho, `collapsable={false}` no wrapper. No iOS 18 ou anterior, `disableTransparentOnScrollEdge` |
| `backgroundColor` da tab bar ignorado | iOS 26+ ignora essas props | Remova. Só valem no iOS 18 ou anterior |
| Crash ao abrir a tela num iPhone com beta | API de vidro ausente | `isGlassEffectAPIAvailable()` antes de renderizar |
| O mini player perde o estado ao trocar a posição | O `BottomAccessory` tem 2 instâncias | Estado em props, contexto ou store |
| A tela remonta ao logar e perde o estado | Abas adicionadas, removidas ou escondidas (`hidden`) com o navegador já visível: remonta e zera o estado | Abas estáticas. Decida o `hidden` antes de montar o navegador (ex.: no layout pós-login) |
| Texto ilegível no vidro | `clear` sobre conteúdo claro, ou cor de marca no rótulo sobre fundo colorido | `regular`, camada escura, rótulos monocromáticos |

## Repos de referência (verificados em 2026-12)

- expo/expo `apps/native-component-list/src/screens/GlassView`: exemplos oficiais, inclusive o fade por opacidade. https://github.com/expo/expo/tree/main/apps/native-component-list/src/screens/GlassView
- expo/expo `apps/router-e2e/__e2e__/native-tabs`: casos de `NativeTabs`. https://github.com/expo/expo/tree/main/apps/router-e2e/__e2e__/native-tabs
- expo/hot-chocolate: app completo com `@expo/ui` e `expo-glass-effect` (SDK 56). https://github.com/expo/hot-chocolate
- callstack/liquid-glass `example/`: https://github.com/callstack/liquid-glass

## Fontes (consultado em 2026-12)

- HIG Materials (Liquid Glass, regular e clear, camada de 35%): https://developer.apple.com/design/human-interface-guidelines/materials
- HIG Color, seção Liquid Glass color: https://developer.apple.com/design/human-interface-guidelines/color
- Adopting Liquid Glass: https://developer.apple.com/documentation/technologyoverviews/adopting-liquid-glass
- UIDesignRequiresCompatibility (ignorado no iOS 27+): https://developer.apple.com/documentation/BundleResources/Information-Property-List/UIDesignRequiresCompatibility
- Expo GlassEffect (SDK 58): https://docs.expo.dev/versions/latest/sdk/glass-effect/ ; tipos em `expo-glass-effect@58.0.6/build/*.types.d.ts`
- Expo Native tabs: https://docs.expo.dev/router/advanced/native-tabs/ ; Stack (headers iOS 26, js-stack): https://docs.expo.dev/router/advanced/stack/ ; Modals/formSheet: https://docs.expo.dev/router/advanced/modals/ ; Zoom transition: https://docs.expo.dev/router/advanced/zoom-transition/ ; Stack.Toolbar: https://docs.expo.dev/router/advanced/stack-toolbar/
- `@expo/ui` (glassEffect, GlassEffectContainer, scrollEdgeEffectStyle): https://docs.expo.dev/versions/latest/sdk/ui/ e `@expo/ui@58.1.1/build/swift-ui/modifiers/index.d.ts`
- `@callstack/liquid-glass` README: https://github.com/callstack/liquid-glass
- MacRumors, iOS 27 Liquid Glass: https://www.macrumors.com/2026/06/10/how-liquid-glass-is-changing-in-ios-27/
- NN/g, "Liquid Glass Is Cracked" (10/10/2025): https://www.nngroup.com/articles/liquid-glass/
