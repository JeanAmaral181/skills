# Vidro e blur fora do Liquid Glass: glassmorphism, materiais e Android

Liquid Glass é da camada de navegação do iOS 26+ (`liquid-glass.md`). Este arquivo cobre o resto:
- blur e translucidez no conteúdo (materiais padrão);
- glassmorphism custom;
- o que o Android mostra no lugar do vidro.

## Quando usar / quando não

Usar:
- **Overlay fixo sobre mídia:** legenda ou controles sobre foto, vídeo ou capa. Header fixo sobre conteúdo que rola.
- **Fundo que você controla** (imagem da marca, gradiente). A NN/g recomenda fundo simples quando dá para controlar.
- **No iOS, no conteúdo:** os materiais padrão (`ultraThin`, `thin`, `regular`, `thick`). A HIG manda escolher pelo uso, não pela cor que o material parece ter.

Não usar:
- Em item de lista, card repetido ou texto longo.
- Sobre fundo variado sem medir o pior caso.
- Android < 12 ou aparelho fraco: vira cor sólida.
- **Sobre mapa ou vídeo no Android.** View baseada em `SurfaceView` não é borrada, e `TextureView` só a partir da API 31 (BlurView da Dimezis, base do `expo-blur`).
- Como único separador de camadas. Com Reduce Transparency, o iOS troca o vidro por cor sólida e a hierarquia precisa continuar de pé.

## Decisões por contexto

| Contexto | iOS | Android 12+ (API 31+) | Android ≤ 11 ou aparelho fraco |
|---|---|---|---|
| Tab bar, header, toolbar | nativo (glass no 26+) | M3 sólido: navigation bar e top app bar em `surfaceContainer` | igual |
| Ação flutuante | `GlassView` | FAB ou `HorizontalFloatingToolbar` do `@expo/ui/jetpack-compose`, em superfície tonal | igual |
| Overlay sobre foto ou vídeo | `BlurView` com tint `systemThinMaterialDark`, ou glass `clear` + camada escura | `BlurView` + `BlurTargetView` com `blurMethod="dimezisBlurViewSdk31Plus"`, ou scrim em gradiente | scrim em gradiente (sem blur) |
| Fundo atrás de modal | sheet nativa | scrim (dim) do M3 | scrim |
| Cartão "de vidro" no conteúdo | material padrão, nunca Liquid Glass | superfície tonal `surfaceContainerHigh` + borda `outlineVariant` | igual |

O que mostrar no Android no lugar do Liquid Glass:
- **Superfícies tonais do M3.** No escuro elas clareiam com a "elevação": `surfaceContainerLowest` → `Low` → `surfaceContainer` → `High` → `Highest` (tons 4, 10, 12, 17, 22).
- **Scrim** para separar camadas.
- **Shape e motion do M3 Expressive** para dar "vida" (`sistema-de-motion.md`).
- A paleta dá para ler em JS com `useMaterialColors()` do `@expo/ui/jetpack-compose`, que inclui a cor dinâmica do Android 12+.

## Legibilidade: a conta que decide

A cor efetiva atrás do texto é a mistura da tinta com o fundo: `C = α·tinta + (1 − α)·fundo`, canal a canal. Calcule nos dois extremos do que pode passar por baixo (o mais claro e o mais escuro) e rode `scripts/contrast.py` com o resultado. Texto pede 4,5:1 e ícone ou borda de controle pede 3:1 (WCAG 1.4.3 e 1.4.11).

Números calculados com a fórmula WCAG `[medido: cálculo local, sem blur nem vibrancy]`:

| Camada | Pior fundo | Texto | α mínimo para 4,5:1 |
|---|---|---|---|
| Tinta branca | preto | `#111111` | ≈ 0,50 (4,78:1) |
| Tinta branca | preto | cinza secundário `#6B6B6B` | > 0,85 (com 0,85 ainda dá 3,78:1) |
| Scrim preto | branco | branco | ≈ 0,55 (4,74:1). Com 0,35, que é o dim da Apple, dá só 2,43:1 |

Leituras:
- **Texto secundário cinza sobre vidro quase nunca passa.** No iOS, use as cores de label do sistema (com vibrancy) ou deixe o secundário fora do vidro.
- **Os 35% da Apple pressupõem o material de vidro de verdade**, com blur e ajuste de luminosidade. Num scrim custom sem blur, você precisa de α ≥ 0,55 sobre fundo branco.
- **Mais blur ajuda em fundo detalhado**, mas não muda a luminância média do fundo: o contraste continua sendo a conta acima. A NN/g diz "More background blur is better, especially with intricate backgrounds".
- **Profundidade:** uma borda fina de baixa opacidade e no máximo uma camada translúcida entre o texto e o conteúdo (NN/g).

## Custo no Android (expo-blur 58)

- **Desde o SDK 55, o blur do `expo-blur` no Android é estável, mas exige código.** O conteúdo borrado vai dentro de `BlurTargetView`, e o `BlurView` recebe `blurTarget={ref}`. Sem isso, o Android mostra um fundo semitransparente. `experimentalBlurMethod` foi substituído por `blurMethod`.
- **Por API:**
  - API 31+ usa `RenderNode`, que é eficiente: o blur roda na Render Thread.
  - Abaixo disso usa `RenderScript` ("much less efficient").
  - `blurMethod="dimezisBlurViewSdk31Plus"` borra só na 31+ e cai para `none` abaixo.
- **Vários BlurViews:** um único `BlurTargetView` para todos é mais eficiente que vários.
- **`blurReductionFactor`** (padrão 4) ajusta a intensidade para ficar parecida com a do iOS.
- **O sistema desliga o blur entre janelas** em economia de bateria, em certos vídeos e por override de desenvolvedor. A doc do AOSP sugere deixar o fundo mais opaco quando isso acontece (alpha 170 com blur, 255 sem). O raio custa GPU: algo como 20 px para blur behind e 80 px para fundo, nunca acima de 150 px.

## Receita: superfície translúcida com fallback em 3 níveis

```tsx
import { useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Platform, View, type ViewStyle } from 'react-native';
import { BlurTargetView, BlurView } from 'expo-blur';

function useReduceTransparency() {
  const [on, setOn] = useState(false);
  useEffect(() => {
    AccessibilityInfo.isReduceTransparencyEnabled().then(setOn); // só iOS
    const sub = AccessibilityInfo.addEventListener('reduceTransparencyChanged', setOn);
    return () => sub.remove();
  }, []);
  return on;
}

const ANDROID_BLUR_OK = Platform.OS === 'android' && Number(Platform.Version) >= 31;

// Mídia (foto, vídeo) dentro do alvo; o overlay vem DEPOIS do conteúdo dinâmico.
export function MediaWithCaption({ media, caption, solid }: { media: React.ReactNode; caption: React.ReactNode; solid: string }) {
  const target = useRef<View>(null);
  const reduce = useReduceTransparency();
  const overlay: ViewStyle = { position: 'absolute', left: 0, right: 0, bottom: 0, padding: 16, overflow: 'hidden' };
  const canBlur = !reduce && (Platform.OS === 'ios' || ANDROID_BLUR_OK);
  return (
    <View>
      <BlurTargetView ref={target}>{media}</BlurTargetView>
      {canBlur ? (
        <BlurView blurTarget={target} blurMethod="dimezisBlurViewSdk31Plus" tint={Platform.OS === 'ios' ? 'systemThinMaterialDark' : 'dark'} intensity={60} style={overlay}>
          {caption}
        </BlurView>
      ) : (
        <View style={[overlay, { backgroundColor: solid }]}>{caption}</View> // sólido: α ≥ 0,92
      )}
    </View>
  );
}
```

Para aparelho fraco sem blur, mesmo na API 31+: `expo-device` expõe `totalMemory` e `deviceYearClass`. O corte é seu: declare o número na proposta como `[estimado]`.

## Checklist da proposta de tela

- [ ] Cada camada translúcida tem função nomeada (separar controle de mídia, manter contexto). Nenhuma é decorativa.
- [ ] Contraste calculado com a fórmula de mistura nos dois extremos do fundo. Texto 4,5:1, ícone 3:1.
- [ ] Texto secundário fora do vidro, ou com label do sistema.
- [ ] Coluna Android preenchida: API 31+, ≤ 30, aparelho fraco, economia de bateria.
- [ ] No Android, nenhum blur em lista, sobre mapa ou sobre vídeo em `SurfaceView`.
- [ ] Reduce Transparency (iOS) troca para sólido e a tela continua hierárquica.
- [ ] Custo declarado: quantos `BlurView`, raio e intensidade, quantos `BlurTargetView`.

## Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| Android mostra só um fundo translúcido, sem blur | `BlurView` sem `BlurTargetView` (jeito antigo, só iOS) | Envolva o conteúdo em `BlurTargetView` e passe `blurTarget` |
| O blur não atualiza quando a lista rola | `BlurView` renderizado antes do conteúdo dinâmico | `BlurView` depois da `FlatList` na árvore (known issue da doc) |
| `borderRadius` ignorado no blur | `BlurView` não recorta | `overflow: 'hidden'` |
| Jank no Android 10 e 11 | caiu no `RenderScript` | `dimezisBlurViewSdk31Plus` ou sólido |
| O vidro fica preto ou vazio sobre o mapa ou player | `SurfaceView` não é borrável | Scrim em gradiente, ou controles sólidos |
| O blur do Android parece mais forte que o do iOS | escala de intensidade diferente | `blurReductionFactor` |
| Texto bom no design e ilegível no aparelho | contraste medido sobre o fundo do mock, não sobre o pior caso | A conta de mistura nos extremos, e teste rolando o conteúdo mais claro e o mais escuro |
| A tela fica "lavada" com Reduce Transparency | a hierarquia dependia só da translucidez | Borda, sombra e tom de superfície, não só alpha |

## Fontes (consultado em 2026-12)

- HIG Materials (materiais padrão, vibrancy, quaternary sobre thin): https://developer.apple.com/design/human-interface-guidelines/materials
- Expo BlurView SDK 58 (Android support, Performance, Known issues) e tipos `expo-blur@58.0.6/build/BlurView.types.d.ts`: https://docs.expo.dev/versions/latest/sdk/blur-view/
- Dimezis BlurView (RenderEffect na 31+, SurfaceView, TextureView): https://github.com/Dimezis/BlurView
- AOSP Window blurs (API 31, desligamento em runtime, raios): https://source.android.com/docs/core/display/window-blurs
- Material Components Android, Color (tonal surfaces) e Dark: https://github.com/material-components/material-components-android/blob/master/docs/theming/Color.md ; https://github.com/material-components/material-components-android/blob/master/docs/theming/Dark.md
- Expo UI Jetpack Compose (Material Colors, `useMaterialColors`, HorizontalFloatingToolbar): https://docs.expo.dev/versions/latest/sdk/ui/jetpack-compose/
- NN/g Glassmorphism (Megan Brown, 07/06/2024): https://www.nngroup.com/articles/glassmorphism/
- WCAG 2.2 Understanding 1.4.3 e 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum ; https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast
- RN AccessibilityInfo (`isReduceTransparencyEnabled`, `reduceTransparencyChanged`): https://reactnative.dev/docs/accessibilityinfo
- expo-device (`totalMemory`, `deviceYearClass`): https://docs.expo.dev/versions/latest/sdk/device/
