# Catálogo de motion: julgar e corrigir (Expo/RN, 2026-12)

Complementa `visual/sistema-de-motion.md` (princípios, tokens `motion.ts`, versões, Reduce Motion). Aqui ficam a **auditoria** (§1, a única parte lida em todo diagnóstico), os **4 pedidos mais comuns** e os **padrões novos** (§2; MO01-MO70 em `data/motion-patterns.csv`, MO69-MO70 são tokens, §4), **receitas conferidas no código-fonte** (§3) e as **correções** ao que já existia.
Base: SDK 58 fixa Reanimated 4.7.1, Worklets 0.13.0, RNGH ~3.3.0, Skia 2.14.0, masked-view 0.3.2, lottie ~7.5.0 (`bundledNativeModules.json` do branch sdk-58). APIs de Reanimated e RNGH conferidas nos tarballs 4.7.1 e 3.5.1.

## 1. Como julgar o motion de um app (10 perguntas)

Rode os greps na raiz do app (`rg -n`). Cada achado vai para o relatório com arquivo:linha, severidade e correção.

| # | Pergunta | O que procurar | Sev. | Correção |
|---|---|---|---|---|
| 1 | A animação roda fora da thread de JS? | `useNativeDriver:\s*false`, `Animated\.(timing\|spring\|decay)\(`, `Animated.event` em gesto | Alta em gesto/scroll; média no resto | Reanimated (`useSharedValue` + `useAnimatedStyle`) ou CSS transition do Reanimated 4 |
| 2 | Anima layout em vez de transform? | `useAnimatedStyle` com `width\|height\|top\|left\|margin\|padding`; `transitionProperty` com `width`/`height` | Alta em lista/loop | `transform` (translate/scale) + `opacity`; reflow com `layout={LinearTransition}` |
| 3 | Tem animação movida por timer ou setState? | `setInterval`, `requestAnimationFrame`, `setTimeout\(.*set[A-Z]`, contador com `useState` por tick | Alta | `withTiming`/`withRepeat` na UI thread; contador = receita R5 |
| 4 | Respeita Reduce Motion? | conte `withRepeat\|animationIterationCount\|loop` vs `useReducedMotion\|reduceMotionChanged\|ReduceMotion` | Alta (acessibilidade) | Reanimated JS já respeita (`ReduceMotion.System`); **CSS animations/transitions não**: conferi o fonte 4.7.1 (`src/css` e `Common/cpp/reanimated/CSS` não citam reduce motion). Condicione à mão |
| 5 | O gesto entrega a velocidade ao soltar? | `onDeactivate\|onEnd` seguido de `withTiming` ou `withSpring` sem `velocity` | Média (parece "morto") | `withSpring(alvo, { velocity: e.velocityY })`; alvo decidido por projeção (R3) |
| 6 | Dá para "pegar" no meio? | gesto que faz `x.value = e.translationX` sem somar a posição inicial; sem `cancelAnimation` no `onBegin` | Média (pulo visível) | `start = y.value` no `onBegin` e `y = start + translation` (R3) |
| 7 | Usa `LayoutAnimation`? | `LayoutAnimation\.(configureNext\|easeInEaseOut)` | Baixa/média | É global e não interrompível; no New Arch o `setLayoutAnimationEnabledExperimental` é no-op (doc RN). Prefira `LinearTransition` |
| 8 | Duração e curva fazem sentido? | `duration:\s*([5-9]\d\d\|\d{4,})`; `withTiming\([^,{]+\)` sem config (padrão 300 ms `Easing.inOut(Easing.quad)`, fonte 4.7.1) | Média | UI 150-300 ms, saída mais curta que entrada (NN/g); entrada com `Easing.out`; gesto = spring |
| 9 | Anima o que é frequente? | `entering=` em item de lista sem limite; `delay\(.*index`; animação em troca de aba, digitação, teclado | Média | Frequente = pouca ou nenhuma animação (HIG, Emil, Rauno). Stagger com teto (R2) |
| 10 | Loop pausa fora de foco? | `withRepeat\(.*-1`, `animationIterationCount: 'infinite'`, Lottie `loop` sem `useFocusEffect`/`useIsFocused` | Média (bateria; o 4.8 só deixa a UI thread ociosa sem animação ativa) | Inicie no `useFocusEffect`, `cancelAnimation` no cleanup |

Extras rápidos: `runOnJS` está deprecado no 4.7.1 (use `scheduleOnRN(fn, ...args)` de `react-native-worklets`); upgrade de Reanimated 3→4 mudou o spring padrão (seção 4): o que era elástico ficou criticamente amortecido.

## 2. Catálogo de padrões (novos)

| Padrão | Quando | Quando NÃO | Receita RN | Nativo iOS / Android | Reduce Motion |
|---|---|---|---|---|---|
| Origem no gatilho (MO46) | menu, popover, tooltip | modal central, toast | `transformOrigin` = centro do botão, scale 0.94→1 + fade (R1) | UIKit `UIContextMenu` / M3 `DropdownMenu` já fazem | só fade |
| Escala mínima 0.9+ (MO47) | qualquer entrada com scale | — | nunca `scale: 0`; 0.93-0.97 (Emil) | idem | sem scale |
| Stagger com teto (MO48) | primeira carga de lista ou grade | paginação, refresh, scroll de volta | `FadeInDown.delay(i*40)` só nos 8 primeiros e só no mount; o resto entra pronto (R2) | `scrollTransition` (MO15) / `animateItem()` | entra pronto |
| Arraste com projeção de momentum (MO49) | sheet, PiP, card arrastável | slider de valor exato | `project(v)` + snap mais próximo + `withSpring({velocity})` (R3) | `presentationDetents` / `ModalBottomSheet` | spring vai direto; gesto segue o dedo |
| Rubber band (MO50) | passar do limite em arraste | lista com fim "duro" do sistema | `(1-1/(x*0.55/d+1))*d` (R3); ou `withDecay({ rubberBandEffect, clamp })` | UIScrollView faz; Compose overscroll stretch | mantém (é manipulação direta) |
| Overshoot só com momentum (MO51) | soltar após flick | abrir por toque | `dampingRatio` 1 no toque, ~0.8-0.85 no flick (WWDC18 803) | `.spring(bounce:)` / spatial | sem overshoot |
| Ação no limiar com haptic (MO52) | swipe de item, pull, deck | scroll comum | `useAnimatedReaction` no cruzamento → `scheduleOnRN(Haptics.selectionAsync)`; ação leve durante o gesto, destrutiva só ao soltar (Rauno) | `sensoryFeedback` / `performHapticFeedback` | haptic fica |
| Zoom nativo lista→detalhe (MO53) | grade de fotos, produto | tela com header; Android | `Link.AppleZoom` do Expo Router (R4) | `.navigationTransition(.zoom)` / `sharedElement` | sistema decide |
| Número que rola (MO54) | saldo, contador, preço | valor que muda a cada frame | coluna 0-9 por dígito, `translateY` em spring (R5); lib `number-flow-react-native` 0.5.1 | `.contentTransition(.numericText(value:))` iOS 17 / `AnimatedContent` | troca seca |
| Pilha 3D de cards (MO55) | escolha binária (match, triagem) | lista que precisa voltar/comparar | `perspective` + `rotateZ/rotateY` pelo `x`, card de trás sobe pelo progresso (R6) | — | sem rotação; botões como alternativa |
| Revelação circular (MO56) | troca de tema, abrir câmera/mídia | navegação comum | Skia `Mask mode="luminance"` + `Circle r={sv}` (R7) | `ViewAnimationUtils.createCircularReveal` (View) | crossfade 150 ms |
| Troca de ícone (MO57) | copiar→ok, play→pause | ícone que pisca sozinho | dois ícones empilhados, opacity + scale 0.8→1, CSS transition 180 ms (R8) | `.contentTransition(.symbolEffect(.replace))` (MO09) | só opacity |
| Celebração pico-fim (MO58) | fim de fluxo raro (1º pedido, meta) | toda gravação, todo like | pop 1→1.15→1 + anel + `notificationAsync(Success)` (R9) | `phaseAnimator` / expressive spatial | ícone estático + haptic + texto |
| Skeleton sincronizado (MO59) | carga > 300 ms com layout conhecido | carga < 300 ms; spinner curto basta | um relógio para todos os ossos, gradiente em `translateX` (R10) | `redacted(reason: .placeholder)` / shimmer | ossos estáticos |
| Saída mais curta (MO60) | todo enter/exit | — | entrada 250-300 ms, saída 150-200 ms | idem | fade |
| Container antes do conteúdo (follow-through) (MO61) | sheet/card que abre com conteúdo | lista longa | conteúdo com `FadeIn.delay(60)` depois do container | `transition` combinada | tudo junto |
| Arco (MO62) | FAB/objeto que viaja na diagonal | movimento curto | x e y com curvas diferentes (x `linear`, y `Easing.out`) dão trajetória curva | `keyframeAnimator` | sem arco, fade |
| Antecipação = estado pressionado (ver `sistema-de-motion.md`) | botão que dispara movimento grande | — | `:active` scale 0.97 (sistema-de-motion) antes do push | sistema | mantém (é feedback) |
| Squash & stretch (MO63) | marca lúdica, pull-to-refresh, bolinha | app financeiro/sério | `scaleX/scaleY` por `interpolate(velocity)`, máx. ±8% | — | sem deformação |
| Destaque do que mudou (MO64) | item atualizado por realtime | lista inteira re-renderizada | só o item novo anima (tint 600 ms), vizinhos `LinearTransition` | idem | tint sem movimento |
| Parallax/stretchy header (MO65) | hero com imagem | lista densa | `useScrollOffset` + `translateY = -offset*0.5`, `scale` no overscroll | `visualEffect` (MO16) / `graphicsLayer` | sem parallax |
| Toast empilhado (MO66) | vários toasts | erro que exige ação | `sonner-native` 0.28 (Reanimated 4); stack = scale `1-0.05*i` | — | fade |
| Carrossel com profundidade (MO67) | vitrine, onboarding | conteúdo que o usuário precisa comparar | `react-native-reanimated-carousel` 5.2: `layout={{ type: 'parallax' }}`, `itemAnimation` | `TabView .page` / `HorizontalPager` | `layout` simples |
| Vidro que materializa (MO68) | toolbar/FAB Liquid Glass | Android; lista | `@expo/ui` `glassEffect`/`glassEffectId` (SDK 58) ou `expo-glass-effect` | `glassEffectTransition(.materialize/.matchedGeometry)`, `glassEffectUnion` iOS 26 | sistema |
| Sequência ilustrada (MO45) | "image sequence" de marca | ícone simples | Rive `@rive-app/react-native` 0.5 (Nitro, dev build) ou Lottie 7.5 | — | frame final estático |

### Os 19 princípios "de app com cara de caro": onde cada um está
| Princípio | No app | Onde |
|---|---|---|
| Exagero | Só no momento de pico (sucesso, conquista); no resto da interface, o movimento é discreto | MO58, R9 |
| Origem do toque | Menu, popover e detalhe nascem do elemento tocado | MO46, MO53, R1, R4 |
| Escalonamento (stagger) | Só na primeira carga, com teto de itens e de tempo total | MO48, R2 |
| Achatar e esticar | Por velocidade, sutil, em elemento solto ou arrastado | MO63 |
| Efeito elástico | Rubber band além do limite; overshoot só com momentum | MO50, MO51, R3 |
| Resposta rápida | Estado pressionado em menos de 100 ms, na UI thread | pergunta 1; `sistema-de-motion.md` |
| Antecipação | Estado pressionado (escala 0,97) antes do movimento grande | tabela acima |
| Lei de Fitts | Alvo grande e perto do polegar; ação no limiar do gesto | H12, MO52, SC de toque em `tipografia-e-oficio.md` |
| Entrada e saída suaves | Spring para o que o dedo move; saída mais curta que a entrada | MO60, MO70, § 4 |
| Lei de Hick | Menos opções por vez; o menu que nasce do botão mostra só o contexto | H13, MO46 |
| Continuidade | O elemento viaja de uma tela à outra (shared element, zoom) | MO29, MO39, MO53 |
| Movimento em curva | Trajetória em arco para deslocamento longo na diagonal | MO62 |
| Destaque do diferente | Anime só o que mudou; o resto fica parado (Von Restorff) | MO64, H32 |
| Tempo certo | Durações da tabela de tokens; nada passa de 500 ms em interação | § 4, `sistema-de-motion.md` |
| Animação interrompível | Pegar no meio sem pulo; velocidade passada ao spring | perguntas 5 e 6, R3 |
| Ação secundária | Elemento de apoio reage depois do principal (follow-through, haptic) | MO61, MO18 |
| Profundidade | Parallax, stretchy header, carrossel com escala; no escuro, superfície mais clara | MO65, MO67, `modo-escuro.md` |
| Frequência de uso | O que se faz 50 vezes por dia quase não anima | pergunta 9 |
| Regra do pico e do fim | Um momento caprichado no sucesso e no fim do fluxo | H34, MO58, R9 |

### Os 4 pedidos mais comuns

**Ícone da aba que reage ao selecionar.** iOS 17+: `.symbolEffect(.bounce, value: selectedTab)` (pulo único), `.symbolEffect(.pulse, isActive:)` (ativo), `.contentTransition(.symbolEffect(.replace))` (outline → filled) (MO01, MO02, MO09; iOS 26 `.drawOn`, MO07). Android: `rememberAnimatedVectorPainter(image, atEnd = selected)` (MO32) ou `animateFloatAsState` com `MotionScheme.expressive()` (MO23); o M3 Expressive já anima o indicador. RN: `NativeTabs` com `Icon sf= md=` dá a tab bar nativa (MO42), mas não documenta animação de seleção: o pulso é componente próprio por cima, com `SymbolView animationSpec` no iOS (MO41, beta) ou Reanimated:
```tsx
const scale = useSharedValue(1);
useEffect(() => { // escreve no shared value fora do render; ReduceMotion.System (padrão) já pula para o fim
  if (focused) scale.value = withSequence(withSpring(1.15, motion.pulse), withSpring(1, motion.pulse));
}, [focused]);
const style = useAnimatedStyle(() => ({ transform: [{ scale: scale.value }] }));
```
Pulso único na seleção, ≤ 250 ms no total (`motion.pulse`). Pulso contínuo só em estado "ao vivo" (gravando, entrega a caminho) e pausado com a aba fora de vista.

**Gradiente lento, quase imperceptível.** iOS 18+: `MeshGradient` em `TimelineView(.animation)` movendo 1 ou 2 pontos (MO17); iOS 26: `.symbolColorRenderingMode(.gradient)` (MO10). Android 13+: `ShaderBrush(RuntimeShader(agsl))` com uniform `time` (MO33); abaixo da API 33, `Brush.linearGradient` com offset animado. RN: Skia `LinearGradient` com `interpolateColors` e `useClock` (MO43); sem Skia, gradiente 2x maior em `translateX`. Nunca anime `colors` do `expo-linear-gradient` frame a frame. "Quase imperceptível" se mede: ΔL* ≤ 8 entre os extremos e ciclo ≥ 6 s; 1 elemento, nunca em lista.

**Sheet que reage ao arrastar:** dono é a receita R3 (abaixo), com o nativo de cada plataforma.

**Transição entre telas.** iOS 18+: `.navigationTransition(.zoom(sourceID:in:))` + `.matchedTransitionSource` (MO14), `matchedGeometryEffect` dentro da tela (MO13). Android: `SharedTransitionLayout` + `Modifier.sharedElement` (MO29), predictive back (MO30). RN: layout animations `entering`/`exiting`/`layout={LinearTransition.springify()}` (MO37, MO38); zoom nativo R4 (MO53); shared element MO39 (versões em `sistema-de-motion.md`). O `Stack` do Expo Router já usa a stack nativa: não reimplemente o push. Para loop decorativo simples, as animações CSS do Reanimated 4 (MO35, MO36) são menos código, mas tratam Reduce Motion à mão (pergunta 4).

## 3. Receitas (Reanimated 4.7 + RNGH 3 hooks)

Imports comuns (R10 usa também `useFocusEffect` do expo-router e `LinearGradient` do expo-linear-gradient; R7 usa `Canvas, Mask, Group, Rect, Circle, Image, makeImageFromView, SkImage` do Skia): `Animated, { Easing, Extrapolation, FadeInDown, LinearTransition, ReduceMotion, cancelAnimation, interpolate, type SharedValue, useAnimatedReaction, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withSequence, withSpring, withTiming } from 'react-native-reanimated'`; `scheduleOnRN` de `react-native-worklets`; `GestureDetector, usePanGesture` de `react-native-gesture-handler` (app com `GestureHandlerRootView`); `* as Haptics from 'expo-haptics'`. Callbacks do `usePanGesture` rodam na UI thread sem `'worklet'` (`runOnJS` padrão `false`); **funções auxiliares chamadas de dentro deles precisam de `'worklet'`**.

**R1. Menu que nasce do botão (origem + saída curta)**
```tsx
type Rect = { x: number; y: number; w: number; h: number }; // de triggerRef.current?.measureInWindow((x,y,w,h)=>...)
function AnchoredMenu({ open, anchor, children }: { open: boolean; anchor: Rect; children: React.ReactNode }) {
  const { width } = useWindowDimensions(); const reduce = useReducedMotion(); const W = 220;
  const left = Math.min(Math.max(8, anchor.x + anchor.w - W), width - W - 8);
  const p = useSharedValue(0);
  useEffect(() => { // Never: com Reduce Motion o fade continua; quem some é o scale
    p.value = withTiming(open ? 1 : 0, { duration: open ? 200 : 150, easing: Easing.out(Easing.cubic), reduceMotion: ReduceMotion.Never });
  }, [open]);
  const a = useAnimatedStyle(() => ({ opacity: p.value, transform: [{ scale: reduce ? 1 : 0.94 + 0.06 * p.value }] }));
  return <Animated.View style={[{ position: 'absolute', top: anchor.y + anchor.h + 6, left, width: W,
    pointerEvents: open ? 'auto' : 'none', transformOrigin: [anchor.x + anchor.w / 2 - left, 0, 0] }, a]}>{children}</Animated.View>;
}
```

**R2. Stagger só na primeira carga, com teto**
```tsx
function Feed({ data }: { data: Item[] }) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []); // linhas montadas depois (scroll, página 2) não animam
  return <Animated.FlatList data={data} keyExtractor={(i) => i.id} itemLayoutAnimation={LinearTransition.duration(200)}
    renderItem={({ item, index }) => (
      <Animated.View entering={!mounted && index < 8 ? FadeInDown.duration(220).delay(index * 40).easing(Easing.out(Easing.cubic)) : undefined}>
        <Row item={item} /></Animated.View>)} />;
}
```
Sem o `mounted`, a virtualização remonta linhas ao rolar de volta e a entrada toca de novo. Sem o teto, o item 60 espera 2,4 s.

**R3. Sheet interrompível com vários detents, projeção e rubber band (o único lugar do sheet arrastável; MO40, MO49, MO50 e `sistema-de-motion.md` apontam para cá)**
```tsx
const project = (v: number, rate = 0.99) => { 'worklet'; return ((v / 1000) * rate) / (1 - rate); }; // WWDC18 803; 0.998 = scroll "normal"
const rubber = (x: number, d: number) => { 'worklet'; return (1 - 1 / ((x * 0.55) / d + 1)) * d; };  // comunidade (Grant Paul, 2013)
export function useSnapSheet(snaps: number[]) { // translateY de cada detent em ordem crescente; snaps[0] = mais aberto
  const y = useSharedValue(snaps[snaps.length - 1]); const start = useSharedValue(0); const moved = useSharedValue(false);
  const snapTo = (v: number) => { 'worklet';
    const t = y.value + project(v);
    const s = snaps.reduce((a, b) => (Math.abs(b - t) < Math.abs(a - t) ? b : a));
    y.value = withSpring(s, { duration: 450, dampingRatio: Math.abs(v) > 500 ? 0.85 : 1, velocity: v }); // momentum ganha overshoot
  };
  const pan = usePanGesture({
    onBegin: () => { cancelAnimation(y); start.value = y.value; moved.value = false; }, // pega onde está
    onActivate: () => { moved.value = true; },
    onUpdate: (e) => { const raw = start.value + e.translationY; y.value = raw < snaps[0] ? snaps[0] - rubber(snaps[0] - raw, 400) : raw; },
    onDeactivate: (e) => snapTo(e.velocityY), // velocityY em pontos por segundo
    onFinalize: () => { if (!moved.value) snapTo(0); }, // toque sem arraste: termina o snap interrompido
  });
  return { pan, style: useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] })) };
}
```
O erro clássico é `y.value = e.translationY` sem somar a posição de partida: ao pegar o sheet em movimento em y=200, ele pula para 0. Antes de escrever sheet própria, prefira o nativo: iOS 16+ `.presentationDetents([.medium, .large])` dá snap, resistência e dismiss interativo (`.presentationBackgroundInteraction(.enabled)` para tocar atrás; iOS 26 recua o sheet das bordas com Liquid Glass); Android `ModalBottomSheet` do M3 com `rememberModalBottomSheetState(skipPartiallyExpanded = false)` e predictive back (MO30); RN `@lodev09/react-native-true-sheet` 4.2.1 (nativa, ativa) ou `presentation: 'formSheet'` da stack; `@gorhom/bottom-sheet` 5 (Reanimated 3.16+ ou 4) só para sheet muito custom, com snap points, `enablePanDownToClose`, `BottomSheetBackdrop` e `keyboardBehavior` (risco no SDK 58: §6 e L11). Oráculo: arrastar 20 px e soltar volta ao detent; flick rápido para baixo fecha mesmo com 40 px; o conteúdo só rola dentro do sheet expandido.

**R4. Card → detalhe com zoom nativo (iOS 18+, SDK 55+, alpha)**
```tsx
<Link href={`/foto/${id}`} asChild><Link.AppleZoom><Pressable><Image source={uri} style={s.thumb} /></Pressable></Link.AppleZoom></Link>
// destino: <Link.AppleZoomTarget><Image source={uri} style={{ flex: 1 }} /></Link.AppleZoomTarget>
```
Só na `Stack` do Expo Router; evite tela com header; Android e iOS < 18 navegam normal. Alternativa cross-platform: `sharedTransitionTag` do Reanimated, ligado por padrão só no 4.8 (dev build, fora do pin do SDK 58).

**R5. Número que rola, acessível**
```tsx
const DIGITS = [0,1,2,3,4,5,6,7,8,9];
function Digit({ d, h }: { d: number; h: number }) {
  const y = useSharedValue(-d * h);
  useEffect(() => { y.value = withSpring(-d * h, { duration: 350, dampingRatio: 0.9 }); }, [d, h]);
  const a = useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] }));
  return <View style={{ height: h, overflow: 'hidden' }}><Animated.View style={a}>
    {DIGITS.map((n) => <Text key={n} style={{ height: h, lineHeight: h, fontVariant: ['tabular-nums'] }}>{n}</Text>)}</Animated.View></View>;
}
export function RollingNumber({ text, h }: { text: string; h: number }) { // text já formatado: "R$ 1.234,56"
  const chars = text.split('');
  return <View accessible accessibilityLabel={text}>
    <View style={{ flexDirection: 'row' }} importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
      {chars.map((c, i) => { const k = chars.length - i; // chave pela direita: a unidade não remonta quando o número cresce
        return /\d/.test(c) ? <Digit key={k} d={+c} h={h} /> : <Text key={k} style={{ lineHeight: h }}>{c}</Text>; })}
    </View></View>;
}
```
`h` = `fontSize * 1.2 * PixelRatio.getFontScale()` para acompanhar Dynamic Type. Sem os dois atributos de acessibilidade, o leitor de tela lê "0 1 2 3...".

**R6. Pilha 3D com swipe (troca atômica na UI thread)**
```tsx
function Deck({ cards, onSwiped }: { cards: CardData[]; onSwiped: (id: string, dir: number) => void }) {
  const { width } = useWindowDimensions(); const SWIPE = width * 0.3;
  const x = useSharedValue(0); const top = useSharedValue(0); const [first, setFirst] = useState(0);
  const pan = usePanGesture({
    onUpdate: (e) => { x.value = e.translationX; },
    onDeactivate: (e) => {
      if (top.value >= cards.length) return; // deck vazio: nada a descartar
      if (Math.abs(x.value) < SWIPE && Math.abs(e.velocityX) < 800) { x.value = withSpring(0, { velocity: e.velocityX, duration: 400, dampingRatio: 0.7 }); return; }
      const dir = Math.sign(x.value || e.velocityX); const id = cards[top.value].id;
      x.value = withSpring(dir * width * 1.5, { velocity: e.velocityX, duration: 300, overshootClamping: true }, (done) => {
        if (!done) return; top.value += 1; x.value = 0; // mesmo frame: sem piscar
        scheduleOnRN(setFirst, top.value); scheduleOnRN(onSwiped, id, dir);
      });
    },
  });
  useAnimatedReaction(() => Math.abs(x.value) > SWIPE, (on, prev) => { if (on && prev === false) scheduleOnRN(Haptics.selectionAsync); });
  return <GestureDetector gesture={pan}><View style={{ flex: 1 }}>
    {cards.slice(first, first + 3).map((c, k) => ({ c, i: first + k })).reverse().map(({ c, i }) => <DeckCard key={c.id} i={i} x={x} top={top} swipe={SWIPE} data={c} />)}
  </View></GestureDetector>;
}
function DeckCard({ i, x, top, swipe, data }: { i: number; x: SharedValue<number>; top: SharedValue<number>; swipe: number; data: CardData }) {
  const reduce = useReducedMotion();
  const a = useAnimatedStyle(() => {
    const d = i - top.value; const isTop = d === 0;
    const depth = isTop ? 0 : Math.max(d - Math.min(Math.abs(x.value) / swipe, 1), 0); // o de trás sobe junto
    return { opacity: d < 0 ? 0 : 1, transform: [{ perspective: 800 }, { translateX: isTop ? x.value : 0 }, { translateY: depth * 14 },
      { scale: 1 - depth * 0.05 }, { rotateZ: isTop && !reduce ? `${x.value / 20}deg` : '0deg' }, { rotateY: isTop && !reduce ? `${-x.value / 25}deg` : '0deg' }] };
  });
  return <Animated.View style={[StyleSheet.absoluteFill, a]}><Card data={data} /></Animated.View>;
}
```
`perspective` vem primeiro no array. Swipe nunca é o único caminho: botões "Passar/Curtir" e `accessibilityActions`.

**R7. Revelação circular (troca de tema) com Skia 2.14**
```tsx
const ref = useRef<View>(null); const r = useSharedValue(0);
const [snap, setSnap] = useState<SkImage | null>(null); const [c, setC] = useState({ x: 0, y: 0 });
async function toggle(x: number, y: number) {
  if (reduce) return setScheme(next); // Reduce Motion: troca direta (ou crossfade)
  setSnap(await makeImageFromView(ref)); setC({ x, y }); setScheme(next); // tema novo renderiza por baixo do retrato do antigo
  r.value = 0; r.value = withTiming(Math.hypot(W, H), { duration: 450, easing: Easing.out(Easing.cubic) }, (f) => { if (f) scheduleOnRN(setSnap, null); });
}
// <View ref={ref} collapsable={false} style={{ flex: 1 }}>{app}</View>  (collapsable={false}: doc do Skia 2.x)
{snap && <Canvas style={[StyleSheet.absoluteFill, { pointerEvents: 'none' }]}>
  <Mask mode="luminance" mask={<Group><Rect x={0} y={0} width={W} height={H} color="white" /><Circle cx={c.x} cy={c.y} r={r} color="black" /></Group>}>
    <Image image={snap} x={0} y={0} width={W} height={H} fit="cover" /></Mask></Canvas>}
```
Skia aceita shared value direto como prop (`r={r}`). `makeImageFromView` some no Skia v3 (doc do main: vira `drawElementImageToTexture` do React Native WebGPU); a 2.14 do SDK 58 ainda tem. Sem Skia: `MaskedView` 0.3.2 com `maskElement` circular animado em `scale`.

**R8. Troca de ícone (copiar → ok)**
```tsx
function CopyIcon({ copied }: { copied: boolean }) {
  const reduce = useReducedMotion(); // CSS transition ignora Reduce Motion: trate aqui
  const t = { transitionProperty: ['opacity', 'transform'], transitionDuration: 180, transitionTimingFunction: 'ease-out' } as const;
  const sc = (on: boolean) => [{ scale: reduce || on ? 1 : 0.8 }];
  return <View style={{ width: 24, height: 24 }}>
    <Animated.View style={[StyleSheet.absoluteFill, t, { opacity: copied ? 0 : 1, transform: sc(!copied) }]}><CopySvg /></Animated.View>
    <Animated.View style={[StyleSheet.absoluteFill, t, { opacity: copied ? 1 : 0, transform: sc(copied) }]}><CheckSvg /></Animated.View></View>;
}
```

**R9. Celebração no fim do fluxo (pico-fim)**
```tsx
function SuccessMark({ done }: { done: boolean }) {
  const reduce = useReducedMotion(); const s = useSharedValue(0.6); const ring = useSharedValue(0);
  useEffect(() => {
    if (!done) return;
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success); // no estado, não no toque
    if (reduce) { s.value = 1; ring.value = 1; return; } // halo some sem animar
    s.value = withSequence(withTiming(1.15, { duration: 160, easing: Easing.out(Easing.cubic) }), withSpring(1, { duration: 350, dampingRatio: 0.5 }));
    ring.value = withTiming(1, { duration: 500, easing: Easing.out(Easing.cubic) });
  }, [done]);
  const mark = useAnimatedStyle(() => ({ opacity: done ? 1 : 0, transform: [{ scale: s.value }] }));
  const halo = useAnimatedStyle(() => ({ opacity: done ? 0.5 * (1 - ring.value) : 0, transform: [{ scale: 1 + 0.6 * ring.value }] }));
  return <View><Animated.View style={[styles.ring, halo]} /><Animated.View style={mark}><CheckSvg /></Animated.View></View>;
}
```
Uma vez por conquista, não a cada salvar. A tela final fica calma, com o próximo passo à vista. Confete, se a marca pedir: `react-native-fast-confetti` 2.0.2 (Skia, peer Reanimated ≥4.1).

**R10. Skeleton shimmer certo**
```tsx
const Clock = createContext<SharedValue<number> | null>(null);
export function SkeletonGroup({ children }: { children: React.ReactNode }) { // um relógio para todos: brilho em fase
  const t = useSharedValue(0);
  useFocusEffect(useCallback(() => { t.value = withRepeat(withTiming(1, { duration: 1400, easing: Easing.linear }), -1); return () => cancelAnimation(t); }, []));
  return <Clock.Provider value={t}>{children}</Clock.Provider>;
}
export function Bone({ style }: { style: ViewStyle }) {
  const t = useContext(Clock)!; const w = useSharedValue(0);
  const a = useAnimatedStyle(() => ({ transform: [{ translateX: interpolate(t.value, [0, 1], [-w.value, w.value]) }] }));
  return <View style={[{ overflow: 'hidden', backgroundColor: '#E6E6E9', borderRadius: 8 }, style]} onLayout={(e) => { w.value = e.nativeEvent.layout.width; }}>
    <Animated.View style={[StyleSheet.absoluteFill, a]}><LinearGradient colors={['transparent', 'rgba(255,255,255,0.4)', 'transparent']}
      start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={StyleSheet.absoluteFill} /></Animated.View></View>;
}
```
Com Reduce Motion, o `withRepeat` infinito não começa e o brilho fica em `-w`, escondido: osso estático sem código extra. Mostre o skeleton só se a carga passar de ~300 ms, com o formato do layout final (sem salto). Nunca anime `colors`.

## 4. Tokens que faltavam (somam à tabela de `sistema-de-motion.md`)

| Fonte | Valor | Uso |
|---|---|---|
| Reanimated 4 `withSpring()` sem config | mass 4, damping 120, stiffness 900 (ζ = 1,0) | criticamente amortecido. No Reanimated 3 era damping 10 / stiffness 100 (ζ = 0,5): **o upgrade tira o bounce** |
| Presets do Reanimated 4.7 | `GentleSpringConfigWithDuration` 550 ms/ζ 1; `SnappySpringConfigWithDuration` 550/0.92 + clamping; `WigglySpringConfigWithDuration` 550/0.75 | use os presets em vez de números soltos |
| `withTiming` sem config | 300 ms, `Easing.inOut(Easing.quad)` | ruim para entrada: passe `Easing.out` |
| `withDecay` | deceleration 0.998, rubberBandFactor 0.6 (exige `clamp`) | fling em lista/canvas |
| Velocidade herdada | ao retargetar, o spring soma a velocidade anterior e a de `config.velocity`; se ela aponta contra o alvo, zera (fonte 4.7.1 `spring.ts`) | não some duas vezes a velocidade do dedo |
| SwiftUI | `.smooth` 0.5/0; `.snappy` 0.5/0.15; `.bouncy` 0.5/0.3; `.interactiveSpring` response 0.15, dampingFraction 0.86 | paridade com `motion.ts` |
| M3 Expressive (spatial) | fast 0.6/800, default 0.8/380, slow 0.8/200 (dampingRatio/stiffness); Standard 0.9/1400, 0.9/700, 0.9/300; effects iguais nos dois: 1.0/3800, 1600, 800 | Expressive só em hero e componentes de destaque |
| response→física (comunidade) | stiffness = (2π/response)², damping = 4π·ζ/response, mass 1 | converter spring Apple em Reanimated |
| NN/g | feedback ~100 ms; modal 200-300 ms; entrada 300 / saída 200-250 ms; 500 ms "drag" | teto de duração |
| Vaul (iOS Sheet na web) | `0.5s cubic-bezier(0.32, 0.72, 0, 1)` | painel web imitando sheet |

## 5. Efeitos web do vídeo: servem no app?

| Efeito | No app? | Equivalente RN | Painel web |
|---|---|---|---|
| Cursor fluido | Não (não há cursor) | iPad com ponteiro: pseudo `:hover` do Reanimated CSS `[comportamento no iPad não verificado]` | React Bits `SplashCursor`/`BlobCursor` |
| Pilha 3D de cards | Sim | R6 | React Bits `Stack`, `CardSwap` |
| Rastro de imagens | Não (depende de mouse) | rastro no arraste do dedo vira ruído; não faça | React Bits `ImageTrail` |
| Transição com máscara | Sim | R7 (Skia) ou MaskedView | `view-transition` (Chrome 111, Safari 18, Firefox 144) |
| Texto embaralhado | Raro (revelar código/PIN) | troca de caracteres por `useFrameCallback` com teto de 400 ms; leitor de tela recebe só o final | GSAP `ScrambleTextPlugin` (GSAP 3.15, grátis) ou React Bits `ScrambledText` |
| Sequência de imagens no scroll | Sim, como animação de marca | Rive/Lottie com progresso ligado ao `useScrollOffset` | `animation-timeline: scroll()` (Chrome 115, Safari 26, Firefox 159) ou GSAP `ScrollTrigger` |
| Botão magnético | Não | iPad ponteiro: `hoverEffect` do sistema `[não verificado no RN]` | Motion (`motion/react` 15) ou React Bits `Magnet` |
| Grade infinita | Sim, com moderação | canvas Skia com pan + `withDecay` | React Bits `GridMotion`, `InfiniteMenu` |
| Texto com física | Raro (empty state lúdico) | Skia + física própria; custa bateria | React Bits `FallingText` |
| Carrossel 3D | Sim | `react-native-reanimated-carousel` 5.2 (`layout`, `itemAnimation`) | React Bits `CircularGallery`, `DepthCarousel` |

## 6. Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| Sheet pula ao ser pego no meio | `y = translationY` sem a posição inicial | `start` no `onBegin` (R3) |
| Flick forte "não pega" | limiar em px/ms copiado da web (Sonner 0.11 px/ms); RNGH dá pontos/s | 0.11 px/ms = 110 pt/s; MO40 precisa da unidade |
| App ficou "duro" depois do upgrade | spring padrão do Reanimated 4 é criticamente amortecido | `dampingRatio` explícito pelos tokens |
| Entrada parece lenta no fim | `withTiming` padrão é ease-in-out | `Easing.out(Easing.cubic)` |
| Card some 1 frame ao trocar | reset de shared value pelo React depois do commit | atualizar índice e `x` juntos no callback (R6) |
| Carrossel quebra no upgrade | v5 trocou `mode/modeConfig` por `layout` e `customAnimation` por `itemAnimation` | `npx rnrc-codemod v5` |
| `makeImageFromView` sumiu | Skia v3 (ainda não publicado; o `latest` é 2.14.0) | ficar na 2.x ou migrar para WebGPU |
| Loop decorativo ignora Reduce Motion | CSS animation fora do `ReduceMotion.System` (confirmado no fonte) | condicionar `animationName` |
| Bottom sheet com gesto estranho no SDK 58 | `@gorhom/bottom-sheet` 5.2.14 sem release desde 05/2026; RNGH 3 `[não verificado]` | True Sheet ou sheet nativo |

## 7. Fontes (consultado em 2026-12)

- Tarballs npm conferidos: react-native-reanimated 4.7.1 e 4.8.1, react-native-gesture-handler 3.5.1, react-native-worklets 0.13.0, @shopify/react-native-skia 2.14.0, expo-haptics 58.0.8.
- Expo `bundledNativeModules.json` sdk-58: https://github.com/expo/expo/blob/sdk-58/packages/expo/bundledNativeModules.json ; Zoom transition: https://docs.expo.dev/router/advanced/zoom-transition/ ; @expo/ui SwiftUI modifiers: https://docs.expo.dev/versions/v58.0.0/sdk/ui/swift-ui/modifiers/
- RNGH `usePanGesture`: https://docs.swmansion.com/react-native-gesture-handler/docs/gestures/use-pan-gesture ; RN transforms: https://reactnative.dev/docs/transforms ; LayoutAnimation: https://reactnative.dev/docs/layoutanimation
- Skia animações: https://wcandillon.github.io/react-native-skia/docs/animations/animations ; snapshot 2.x (tag v2.14.0) e migração v3: https://github.com/wcandillon/react-native-skia/tree/main/apps/docs/content/docs
- Apple HIG Motion: https://developer.apple.com/design/human-interface-guidelines/motion ; WWDC18 803: https://developer.apple.com/videos/play/wwdc2018/803/ ; `Animation.snappy/.bouncy/.smooth` e `interactiveSpring`: https://developer.apple.com/documentation/swiftui/animation ; `numericText(value:)`: https://developer.apple.com/documentation/swiftui/contenttransition/numerictext(value:) ; `GlassEffectTransition`: https://developer.apple.com/documentation/swiftui/glasseffecttransition ; `glassEffectUnion`: https://developer.apple.com/documentation/swiftui/view/glasseffectunion(id:namespace:)
- Projeção e spring (comunidade): https://github.com/nathangitter/fluid-interfaces ; rubber band: https://gist.github.com/originell/6961057
- M3 tokens: https://github.com/androidx/androidx/blob/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/ExpressiveMotionTokens.kt (e `StandardMotionTokens.kt`)
- Emil Kowalski: https://emilkowal.ski/ui/great-animations , https://emilkowal.ski/ui/you-dont-need-animations , https://emilkowal.ski/ui/7-practical-animation-tips , https://emilkowal.ski/ui/building-a-drawer-component , https://emilkowal.ski/ui/building-a-toast-component
- Rauno: https://rauno.me/craft/interaction-design ; Josh Comeau: https://www.joshwcomeau.com/animation/a-friendly-introduction-to-spring-physics/ ; UX in Motion: https://uxmag.com/articles/creating-usability-with-motion-the-ux-in-motion-manifesto ; NN/g: https://www.nngroup.com/articles/peak-end-rule/ , https://www.nngroup.com/articles/animation-duration/
- Libs: react-native-reanimated-carousel 5.2.2 (https://rn-carousel.dev/migration-v5), number-flow-react-native 0.5.1, sonner-native 0.28.0, @lodev09/react-native-true-sheet 4.2.1, @rive-app/react-native 0.5.20, lottie-react-native 7.5.2, react-native-fast-confetti 2.0.2 (npm registry).
- Repos (estrelas/último push): software-mansion/react-native-reanimated 11,1k/2026-12-10 (`apps/common-app`); wcandillon/can-it-be-done-in-react-native 4,2k/2025-05-19; wcandillon/react-native-redash 2,1k/2026-08-04; callstack/liquid-glass 1,7k/2026-09-15; expo/examples (`with-reanimated`, `with-skia`) 3,8k/2026-11-16; dohooo/react-native-reanimated-carousel 3,4k/2026-11-15.
- Web: Motion https://motion.dev/docs/react ; GSAP grátis https://gsap.com/pricing/ ; React Bits https://github.com/DavidHDev/react-bits ; suporte CSS via @mdn/browser-compat-data 8.1.13.
