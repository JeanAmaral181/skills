# Sistema de motion: tokens, coreografia e interrupção em RN

`16-motion-e-microinteracoes.md` já cobre os princípios, os 4 pedidos comuns e o catálogo MO01 a MO45 (MO46 a MO70, auditoria e receitas em `motion-catalogo.md`). Aqui fica o **sistema**: tokens que viram código, versões reais, Reduce Motion em detalhe, interrupção e o que mudou no fim de 2026.

## Versões que mudam o código (2026-12)

| | SDK 57 | SDK 58 (atual) | Fora do pin do SDK |
|---|---|---|---|
| RN | 0.86.3 | 0.88.2 | 0.89.0 (09/12/2026) |
| Reanimated / Worklets | 4.5.1 / 0.10.1 | 4.7.1 / 0.13.0 | 4.8.1 / 0.14.x (RN 0.87 a 0.89) |
| Gesture Handler | ~2.32: API builder (`Gesture.Pan()`) | ~3.3: API de hooks (`usePanGesture`) | 3.5.1 |
| Shared element (Reanimated) | experimental, por flag | experimental, por flag | **4.8: ligado por padrão** |

O Reanimated 4.8 move a própria view (não uma cópia) e segue native stack, modal, sheet, gesto de voltar e lista rolada. No SDK 58 dá para subir para 4.8 + Worklets 0.14 em **dev build** (o Expo Go só tem o que o SDK fixou). No Android, `react-native-screens` ≥ 4.28 (o SDK 58 fixa ~4.31). Na proposta, declare: "SET exige Reanimated 4.8 fora do pin do SDK".

## Quando usar / quando não

- **Usar** para continuidade espacial (de onde veio, para onde foi), feedback de estado (pressionado, enviado, falhou) e atenção a mudança que o usuário não causou.
- **Não usar** em interação muito frequente com controle custom (HIG), em animação que bloqueia input ("Let people cancel motion") nem como único portador de informação ("Make motion optional"). Evite oscilação contínua perto de 0,2 Hz (a HIG cita para visionOS; aqui é regra de conforto `[opinião]`).

## Tokens de motion (uma tabela, três plataformas)

| Token semântico | Uso | Reanimated 4 | Apple (SwiftUI) | Material |
|---|---|---|---|---|
| `motion.press` | escala ou cor ao pressionar | CSS transition 100 a 150 ms (pseudo `:active`) | sistema | effects fast |
| `motion.state` | chip, toggle, troca de conteúdo | `withTiming` 200 a 250 ms, ou spring `{ duration: 250, dampingRatio: 1 }` | `.spring(duration: 0.25)` | effects default |
| `motion.spatial` | sheet, card que expande, reflow | `withSpring({ duration: 400, dampingRatio: 0.9 })` | `.spring(duration: 0.4, bounce: 0.1)` | spatial default (damping 0.9, stiffness 700, MO24) |
| `motion.default` | padrão de tudo que é interativo | `withSpring({ duration: 500, dampingRatio: 1 })` | `.spring()`: duração 0.5, bounce 0 | |
| `motion.celebrate` | sucesso raro | `dampingRatio: 0.6` | `bounce: 0.4` | expressive spatial |
| `motion.nav` | push, pop, tab | **sistema** (native stack, `NativeTabs`) | sistema | sistema |

Conversão: o `bounce` da Apple vai de 0 (amortecimento crítico) a 1 (sem amortecimento), e o `dampingRatio` do Reanimated vai de 1 (crítico) a 0. Use `dampingRatio ≈ 1 − bounce`: os extremos batem pelas duas docs, os valores do meio são aproximação `[inferido]`. Nas duas, `duration` é perceptual. No Reanimated, a duração real é cerca de 1,5x (doc).

```ts
// theme/motion.ts: o único lugar com números de animação
export const motion = {
  press: { transitionDuration: 120 },
  state: { duration: 250, dampingRatio: 1 },
  spatial: { duration: 400, dampingRatio: 0.9 },
  default: { duration: 500, dampingRatio: 1 },
  celebrate: { duration: 600, dampingRatio: 0.6 },
  stagger: 50, // ms entre itens (MO37 usa 30 a 80)
} as const;
```

## Coreografia (regras de casa)

1. **Um protagonista por transição.** O resto acompanha com fade ou segue depois, com stagger.
2. **O container chega primeiro, o conteúdo depois.** A saída não tem stagger e é mais curta que a entrada `[opinião, sem fonte]`.
3. **Tudo que reage a gesto é spring**, com a velocidade do dedo (`velocity` no `withSpring`). Tempo fixo fica para fade e cor.
4. **Navegação é do sistema.** Animação própria só dentro da tela.

## Interrupção

- **Atribuir uma animação nova a um shared value cancela a anterior.** O spring parte da posição atual (e, pelo que observamos, da velocidade atual `[inferido]`), então nunca espere o `callback` para aceitar input.
- **No gesto:** no `onBegin`, `cancelAnimation(sv)` para "pegar" o elemento em movimento. No `onDeactivate`, `withSpring(alvo, { ...motion.spatial, velocity: e.velocityY })`.
- **Toggle rápido:** o spring reverte do meio do caminho. Não use `withSequence` para estados que o usuário pode desfazer.

## Receita: botão com feedback sem re-render + gesto com velocidade

```tsx
import Animated, { cancelAnimation, useAnimatedStyle, useSharedValue, withSpring } from 'react-native-reanimated';
import { GestureDetector, usePanGesture } from 'react-native-gesture-handler'; // RNGH 3 (SDK 58)
import { Pressable } from 'react-native';
import { motion } from '@/theme/motion';

const APressable = Animated.createAnimatedComponent(Pressable);

// 1) Press state por pseudo-seletor (Reanimated 4.5+): sem useState e sem onPressIn
export const PressableCard = (p: React.ComponentProps<typeof Pressable>) => (
  <APressable {...p} style={[p.style as object, {
    transform: { default: [{ scale: 1 }], ':active': [{ scale: 0.97 }] },
    transitionDuration: motion.press.transitionDuration,
  }]} />
);

// 2) Sheet arrastável que respeita a velocidade e pode ser "pega" no meio
export function useSheetDrag(closedY: number) {
  const y = useSharedValue(0);
  const start = useSharedValue(0);
  const pan = usePanGesture({
    onBegin: () => { cancelAnimation(y); start.value = y.value; }, // pega onde está, sem pulo
    onUpdate: (e) => { y.value = Math.max(0, start.value + e.translationY); },
    onDeactivate: (e) => {
      const close = e.velocityY > 800 || y.value > closedY / 2; // limiar [estimado]
      y.value = withSpring(close ? closedY : 0, { ...motion.spatial, velocity: e.velocityY });
    },
  });
  const style = useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] }));
  return { pan, style, GestureDetector };
}
```

`velocityY` vem em pontos por segundo. Versão com vários detents, projeção de momentum e rubber band: receita R3 de `visual/motion-catalogo.md`.

No SDK 57 (RNGH 2.32), o mesmo gesto é `Gesture.Pan().onBegin(...).onUpdate(...).onEnd(...)`. A tabela de nomes está no guia "Upgrading to 3".

## Reduce Motion: o que o Reanimated faz sozinho e o que não faz

- **O padrão de toda animação é `ReduceMotion.System`.** Com o ajuste ligado, `withSpring`/`withTiming` vão direto ao valor final, `withRepeat` infinito não começa e layout animations (`entering`, `exiting`, `layout`) chegam ao fim na hora.
- **`useReducedMotion()` devolve o valor da abertura do app e não re-renderiza quando muda.** Para reagir na hora, ouça `AccessibilityInfo.addEventListener('reduceMotionChanged', ...)`.
- **CSS animations e transitions ignoram Reduce Motion** (conferido no fonte do Reanimated 4.7.1). Trate você: `animationName` só quando `!reduce`, ou loop trocado por estado estático.
- **Substitua, não apague.** Movimento espacial grande vira fade de 150 a 200 ms (MO21), e a informação continua chegando por texto ou haptic.
- **iOS "Preferir transições cross-fade":** `AccessibilityInfo.prefersCrossFadeTransitions()`. E `<ReducedMotionConfig mode={ReduceMotion.Never} />` muda o app inteiro: não use para "salvar" uma animação.

## 60/120 fps

- **Orçamento:** 16,7 ms a 60 Hz e 8,3 ms a 120 Hz (`17-performance-cross-platform.md`).
- **iPhone ProMotion só passa de 60 Hz com `CADisableMinimumFrameDurationOnPhone = true`** no Info.plist. Os templates do RN e do Expo bare já trazem a chave. Se alguém tirou, tudo trava em 60.
- **Reanimated 4.8:** "an app with no running animations can go idle". Loop infinito mantém a UI thread acordada: pause fora de foco.

## Haptic junto com o motion (tokens)

| Evento | iOS (`expo-haptics`) | Android | Momento |
|---|---|---|---|
| Seleção (tab, segmento, picker) | `selectionAsync()` | `performAndroidHapticsAsync(AndroidHaptics.Segment_Tick)` `[nome conferido no enum; uso sugerido]` | no início da troca |
| Sucesso / erro | `notificationAsync(Success / Error)` | `AndroidHaptics.Confirm` / `Reject` | quando o estado muda, não no toque |
| Toggle / arraste (início e fim) | `selectionAsync()` / `impactAsync(Light)` | `Toggle_On`/`Toggle_Off`, `Gesture_Start`/`Gesture_End` | na transição ou no limiar do snap |

No iOS, o haptic não toca em Low Power Mode (doc do Expo): nunca é o único feedback.

## Checklist da proposta de tela

- [ ] Toda animação usa um token de `motion.ts`. Nenhum número solto.
- [ ] Protagonista, ordem e stagger declarados. Navegação = sistema.
- [ ] Interrupção descrita: o que acontece se o usuário tocar no meio.
- [ ] Reduce Motion por animação: "vira fade", "some" ou "estático". Loops CSS tratados à mão.
- [ ] Haptic por evento (tabela acima), nunca em scroll.
- [ ] Versões: SET só com Reanimated 4.8 em dev build; RNGH 3 só no SDK 58+.

## Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| O sheet "pula" ao ser pego no meio | gesto ignora a animação em curso | `cancelAnimation` no `onBegin` e `velocity` no spring |
| Animação "travada" em 60 Hz no iPhone Pro | sem `CADisableMinimumFrameDurationOnPhone` | Recoloque a chave no Info.plist |
| Reduce Motion ligado no meio da sessão e nada muda | `useReducedMotion` lê só na abertura | Listener `reduceMotionChanged` |
| O loop decorativo continua com Reduce Motion | CSS animation fora do `ReduceMotion.System` | Condicione `animationName` |
| `sharedTransitionTag` sem efeito no SDK 58 | Reanimated 4.7: flag desligada | 4.8 em dev build, ou o flag `ENABLE_SHARED_ELEMENT_TRANSITIONS` |
| Crash no Android em `pullTransaction` na abertura com SET | `react-native-screens` < 4.28 | Atualize o screens |
| `usePanGesture is not a function` | projeto no SDK 57 (RNGH 2.32) | API builder, ou subir de SDK |
| Coreografia "atrasada" na soma de ms | `duration` do spring é perceptual: a real é ~1,5x no Reanimated | Encadeie por callback ou delay medido no aparelho |

## Repos de referência (verificados em 2026-12)

- Reanimated `apps/common-app`: exemplos oficiais (layout, CSS, SET). https://github.com/software-mansion/react-native-reanimated/tree/main/apps/common-app
- Rainbow: motion e Skia em app de produção (ainda no Reanimated 3.19.5). https://github.com/rainbow-me/rainbow

## Fontes (consultado em 2026-12)

- HIG Motion: https://developer.apple.com/design/human-interface-guidelines/motion
- SwiftUI `spring(duration:bounce:blendDuration:)`: https://developer.apple.com/documentation/swiftui/animation/spring(duration:bounce:blendduration:)
- Reanimated: withSpring (duration, dampingRatio, velocity), Accessibility, useReducedMotion, ReducedMotionConfig, CSS pseudo selectors, Shared Element Transitions: https://docs.swmansion.com/react-native-reanimated/ (fonte em `docs/docs-reanimated/docs/` do repo)
- Reanimated releases 4.5.0, 4.7.0 e 4.8.0: https://github.com/software-mansion/react-native-reanimated/releases
- Gesture Handler 3, upgrading e usePanGesture: https://docs.swmansion.com/react-native-gesture-handler/
- Expo `bundledNativeModules.json` (sdk-57, sdk-58): https://github.com/expo/expo/blob/sdk-58/packages/expo/bundledNativeModules.json
- `CADisableMinimumFrameDurationOnPhone`: https://developer.apple.com/documentation/BundleResources/Information-Property-List/CADisableMinimumFrameDurationOnPhone
- expo-haptics (enum `AndroidHaptics` em `expo-haptics@58.0.8`): https://docs.expo.dev/versions/latest/sdk/haptics/
- RN AccessibilityInfo (`reduceMotionChanged`, `prefersCrossFadeTransitions`): https://reactnative.dev/docs/accessibilityinfo
