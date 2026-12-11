# Detalhes de acabamento: os 10 que separam "bom" de "premium"

Use na fase de proposta e no polimento de tela que já funciona. Cada detalhe tem o que é, quando usar e como fazer no app (React Native/Expo) e no painel web. Suporte conferido no React Native 0.86 instalado (`StyleSheetTypes.d.ts`) e na documentação oficial, consultado em 2026-12. **[prática]** = regra de ofício sem número oficial.

Ordem de impacto em app mobile: 1, 2, 8, 5, 6, 10, 3, 4, 7. O 9 vale só para web e PWA.

| # | Detalhe | No app (RN/Expo) | No painel web |
|---|---|---|---|
| 1 | Raio concêntrico | Raio de dentro = raio de fora menos o padding | Igual |
| 2 | Borda com transparência | `borderColor: 'rgba(255,255,255,0.08)'` no escuro, `rgba(0,0,0,0.08)` no claro | `border: 1px solid rgb(255 255 255 / 0.08)` |
| 3 | Paleta em OKLCH | Desenha em OKLCH e entrega em hex: o RN não lê `oklch()` | `oklch()` direto no CSS |
| 4 | Gradiente em OKLCH | Paradas calculadas em OKLCH e entregues em hex | `linear-gradient(in oklch, ...)` |
| 5 | Traço do ícone no peso da fonte | `weight` do `SymbolView` (expo-symbols) ou `strokeWidth` do ícone | `stroke-width` acompanhando o `font-weight` |
| 6 | Máscara com fade na borda de rolagem | `MaskedView` (`@react-native-masked-view/masked-view`) com gradiente | `mask-image: linear-gradient(...)` |
| 7 | Blur na troca de ícone | Android: `filter: [{blur}]`. iOS: opacidade + escala (o RN não faz blur em `filter` no iOS) | `filter: blur()` na transição |
| 8 | Profundidade no modo escuro | Superfície mais clara quanto mais alta, borda clara sutil no topo; sombra quase não aparece | Igual, com `box-shadow` só de apoio |
| 9 | `dvh` no mobile | Não se aplica: use `useWindowDimensions` e safe area | `100dvh` no lugar de `100vh` |
| 10 | Multiply em fundo branco | `mixBlendMode: 'multiply'` (New Architecture; no Android, 10+) | `mix-blend-mode: multiply` |

## 1. Raio concêntrico
**O que é:** card de raio 24 com padding 8: o elemento de dentro tem raio 16, não 24. Raio igual dentro e fora faz a curva de dentro parecer mais gorda e "descolada".
**Regra:** `raioInterno = max(raioExterno - padding, 0)`. Vale para botão dentro de card, imagem dentro de célula, sheet dentro da tela (no iPhone, o raio da tela manda). No iOS 26, o SwiftUI tem `ConcentricRectangle` para isso; no RN, calcule no token.
**Achado típico:** `borderRadius` igual em pai e filho com padding entre eles.

## 2. Borda com transparência
**O que é:** borda de 1 px em branco ou preto com 6 a 12% de opacidade, no lugar de um cinza sólido. Ela se adapta a qualquer fundo (card sobre imagem, sobre gradiente, sobre vidro) sem virar uma linha "pintada". **[prática]**
**Regra:** escuro `rgba(255,255,255,0.06 a 0.10)`; claro `rgba(0,0,0,0.06 a 0.10)`. No iOS, `StyleSheet.hairlineWidth` para a linha mais fina da tela.
**Achado típico:** `borderColor: '#333'` que some no card escuro e grita no claro.

## 3. Paleta em OKLCH
**O que é:** em OKLCH, o L (luminosidade) é percebido de forma uniforme: o tom 500 de azul e o 500 de amarelo parecem igualmente claros, o que não acontece em HSL. Rampas e estados (hover, pressionado, desabilitado) saem consistentes.
**Como:** `python3 scripts/oklch.py ramp "#E8792B" --steps 9` gera a rampa no mesmo matiz, com L em passos iguais, já em hex (cor fora do sRGB perde croma, mantém L e matiz). `python3 scripts/oklch.py hex "#E8792B"` mostra o `oklch()` de uma cor. Confira o contraste do resultado com `scripts/contrast.py`.
**No app:** o React Native não interpreta `oklch()` (o `normalize-colors` do RN 0.86 não tem esse formato): o token guarda o hex gerado. **No web:** `oklch()` direto (MDN).

## 4. Gradiente em OKLCH
**O que é:** gradiente interpolado em sRGB entre cores distantes passa por uma faixa cinza e opaca no meio. Em OKLCH ele mantém a saturação.
**Como:** `python3 scripts/oklch.py gradient "#E8792B" "#7B3FE4" --stops 7` devolve as paradas em hex para `expo-linear-gradient` ou `experimental_backgroundImage` (ainda experimental no RN 0.86). **No web:** `linear-gradient(in oklch, #E8792B, #7B3FE4)` (MDN, `color-interpolation-method`).

## 5. Traço do ícone no peso da fonte
**O que é:** ícone ao lado de texto tem o traço do mesmo "peso" do texto. Texto semibold com ícone de traço fino parece desalinhado. **[prática]**
**Como:** SF Symbols via `SymbolView` (expo-symbols) recebe `weight` igual ao da fonte ao lado; Lucide e similares usam `strokeWidth` (regular por volta de 1,5 a 2 no tamanho 24, mais grosso no bold). Tamanho do ícone acompanha a altura de letra do texto, não o tamanho do container.

## 6. Máscara com fade na borda de rolagem
**O que é:** lista ou carrossel que rola some num degradê suave na borda, em vez de um corte seco. Diz "tem mais aqui" (Gestalt de continuidade, H41).
**Como no app:** `MaskedView` com um gradiente de opaco para transparente nos últimos 16 a 24 pt da borda. No iOS 26, as barras nativas já aplicam o efeito de borda de rolagem: não duplique. **No web:** `mask-image: linear-gradient(to bottom, black 85%, transparent)`.
**Não use** em lista com texto que o usuário precisa ler até a última linha sem rolar.

## 7. Blur na troca de ícone
**O que é:** ícone que muda de estado (copiar → copiado, play → pausa) troca com um cruzamento rápido: o velho sai desfocando e encolhendo, o novo entra. Parece físico. **[prática]**
**Como:** 150 a 250 ms, opacidade e escala de 0,8 para 1 com Reanimated. Blur só onde existe: `filter: [{ blur: 4 }]` funciona no Android (New Architecture); no iOS o `filter` do RN só aceita `brightness` e `opacity`, então fica opacidade e escala. O `expo-symbols` anima o símbolo com `bounce`, `pulse` e `scale`; troca de símbolo animada não está na API instalada. Reduce Motion: só troca, sem escala nem blur. **No web:** `transition: filter 200ms, opacity 200ms`.

## 8. Profundidade no modo escuro
**O que é:** no escuro, sombra quase não aparece. A altura vem da superfície mais clara (base, card, sheet, menu) e de uma borda clara sutil no topo do elemento elevado.
**Como:** tons de superfície e regras em `modo-escuro.md`; borda com transparência (detalhe 2). Nunca preto puro no card sobre preto puro.

## 9. `dvh` no mobile (web e PWA)
**O que é:** no navegador do celular, `100vh` conta a altura sem a barra de endereço, e o botão fixo no rodapé fica escondido atrás dela. `100dvh` acompanha a barra visível; `svh` e `lvh` são o menor e o maior caso (MDN, `length`).
**Regra:** tela cheia em painel web ou PWA usa `min-height: 100dvh`. No app nativo não existe `vh`: use `useWindowDimensions` e `react-native-safe-area-context`.

## 10. Multiply em fundo branco
**O que é:** foto de produto com fundo branco sobre uma superfície levemente colorida mostra um retângulo branco. `multiply` faz o branco virar a cor da superfície e o produto parece recortado.
**Como no app:** `mixBlendMode: 'multiply'` na imagem, com `isolation: 'isolate'` no container para não misturar com o resto da tela. Exige New Architecture; no Android, 10 ou mais. **No web:** `mix-blend-mode: multiply`.
**Não use** no modo escuro (multiply escurece tudo) nem em foto de pessoa ou com fundo não branco.

## Checklist para a proposta
- [ ] Raios concêntricos em todo elemento aninhado (1)
- [ ] Bordas em branco ou preto translúcido, nunca cinza fixo (2)
- [ ] Rampa de cor gerada em OKLCH e contraste medido (3)
- [ ] Gradiente com paradas em OKLCH (4)
- [ ] Peso do ícone igual ao do texto ao lado (5)
- [ ] Borda de rolagem com fade onde há mais conteúdo (6)
- [ ] Troca de ícone com cruzamento, e Reduce Motion respeitado (7)
- [ ] Altura no escuro por superfície, não por sombra (8)
- [ ] `dvh` em tela cheia de web ou PWA (9)
- [ ] Multiply em foto de fundo branco sobre superfície clara (10)

## Armadilhas
| Sintoma | Causa | Correção |
|---|---|---|
| Botão dentro do card parece "inchado" nos cantos | Mesmo raio no pai e no filho | Raio interno = externo menos padding |
| Borda some no escuro e pesa no claro | Cinza sólido fixo | Branco ou preto translúcido por tema |
| Gradiente com faixa cinza no meio | Interpolação em sRGB | Paradas em OKLCH (`oklch.py gradient`) |
| Cor `oklch()` aparece preta ou some no app | O RN não lê `oklch()` | Token em hex gerado pelo script |
| Blur da troca de ícone não aparece no iPhone | `filter: blur` do RN é só Android | Opacidade e escala no iOS |
| Foto com retângulo branco no card bege | Fundo branco da imagem | `mixBlendMode: 'multiply'` + `isolation` |
| Botão do rodapé escondido no Safari do celular | `100vh` | `100dvh` |

Fontes (consultado em 2026-12): React Native View Style Props (filter, mixBlendMode, isolation): https://reactnative.dev/docs/view-style-props · tipos do RN 0.86 instalado (`react-native/Libraries/StyleSheet/StyleSheetTypes.d.ts`) · expo-symbols: https://docs.expo.dev/versions/latest/sdk/symbols/ · Apple `ConcentricRectangle`: https://developer.apple.com/documentation/swiftui/concentricrectangle · MDN oklch: https://developer.mozilla.org/en-US/docs/Web/CSS/color_value/oklch · MDN color-interpolation-method: https://developer.mozilla.org/en-US/docs/Web/CSS/color-interpolation-method · MDN mask-image: https://developer.mozilla.org/en-US/docs/Web/CSS/mask-image · MDN mix-blend-mode: https://developer.mozilla.org/en-US/docs/Web/CSS/mix-blend-mode · MDN length (dvh, svh, lvh): https://developer.mozilla.org/en-US/docs/Web/CSS/length · OKLab (fórmulas do `oklch.py`): https://bottosson.github.io/posts/oklab/
