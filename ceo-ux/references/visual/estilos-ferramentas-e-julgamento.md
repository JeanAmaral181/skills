# Estilos visuais, ferramentas e como se julga um app "premium"

Para quê: dar nome ao estilo que a tela tenta ter, dizer se ele cabe no produto, apontar a imitação ruim e ensinar a correção em Expo/RN. Complementa sem repetir: Liquid Glass (`visual/liquid-glass.md`), vidro e blur (`visual/vidro-e-blur.md`), acabamento (`visual/detalhes-de-acabamento.md`), anti-slop (`07`), benchmark (`10`), libs (`15`, `data/ui-libraries.csv`).
Base: Expo SDK 58, RN 0.88, iOS 26/27, Material 3 Expressive. Versões do npm conferidas em 2026-12-11.

## 1. Estilos visuais ("morphisms")

Regra de casa: o estilo é uma decisão de marca e de categoria, não um efeito. Um app tem **um** estilo dominante. No iOS ele convive com o Liquid Glass na camada de navegação; no Android, com o M3 Expressive. Nenhum estilo autoriza tirar o significante do que é tocável.

### 1.1 O que é, onde cabe, o risco

| Estilo | O que define | Cabe em (categoria) | Risco de acessibilidade | Android fraco |
|---|---|---|---|---|
| Skeuomorfismo | objeto real imitado (textura, relevo, material) para ensinar o uso (NN/g) | ferramenta que imita objeto: câmera, música, instrumento; "tátil" premiado (Not Boring Camera, finalista ADA 2026) | baixo, se o contraste for medido; ruído de textura atrás de texto | textura em bitmap pesa memória; prefira vetor ou Skia |
| Flat | sem relevo, sem sombra, cor chapada | utilitário denso (produtividade, admin) | **alto**: sem significante, o usuário hesita. Estudo NN/g (n=71): +22% de tempo e +25% de fixações com significante fraco | leve |
| Material (M3 / M3 Expressive) | superfícies tonais, elevação por tom, forma e motion expressivos | padrão no Android para qualquer categoria | baixo (sistema já mede); cuidado com cor dinâmica sobre marca | leve, é o nativo |
| Neumorfismo (soft UI) | elemento da mesma cor do fundo, borda feita por sombra clara + escura | quase nenhuma; no máximo card decorativo, nunca controle | **alto**: a borda nasce do fundo e raramente chega a 3:1 de contraste não-texto (WCAG 1.4.11); estado "pressionado" por sombra interna é invisível | 2 sombras por elemento em lista custa [estimado] |
| Glassmorphism | translucidez + blur para separar frente e fundo (NN/g) | sobre foto, mapa e vídeo: viagem, mídia, câmera | **alto** com fundo variável; exige fallback de Reduce Transparency | blur em lista é vetado (`17`) |
| Liquid Glass | material dinâmico só na camada de controles e navegação (HIG Materials) | todo app iOS 26+, só na navegação | Reduce Transparency e Increase Contrast; "clear" só sobre fundo rico | não existe: Android usa M3 |
| Claymorphism | forma "de massinha": 2 sombras internas + 1 externa grande (Malewicz, 2021) | infantil, educação, gamificado, onboarding ilustrado | médio: sombra não comunica estado; texto sobre cor pastel | 3 sombras por elemento [estimado] |
| Neo-brutalismo | alto contraste, borda grossa, sombra sólida deslocada, cor primária forte, tipo marcante (NN/g) | marca jovem que quer se destacar: criador, cripto, social de nicho | médio: pares vibrantes (amarelo + ciano) reprovam; hierarquia se perde se tudo grita | leve (sombra sólida sem blur) |
| Bento grid | blocos de tamanhos diferentes numa grade, tamanho = importância | dashboard pessoal: saúde, finanças, resumo do dia | baixo; leitor de tela precisa de ordem lógica entre blocos | leve |
| Aurora / mesh gradient | gradiente de várias cores em malha, às vezes animado | hero, empty state, tela de conquista, meditação e bem-estar | **alto** se houver texto em cima: o contraste muda ponto a ponto | estático ok; animado contínuo custa GPU [estimado] |
| Profundidade espacial (visionOS-like) | camadas com parallax, sombra suave, escala ao tocar, vidro | viagem, mídia, compras de alto valor | Reduce Motion tem que desligar parallax | parallax por sensor em toda tela custa bateria [estimado] |
| Monocromático mínimo | 1 cor de acento (ou nenhuma), hierarquia só por tipo, peso e espaço | produtividade, finanças pro, leitura (Linear, Things) | baixo, se o acento for usado só para ação e estado | leve |

### 1.2 Como construir em RN e como pegar a imitação ruim

| Estilo | Construir em Expo/RN (verificado) | Sinal de imitação ruim | Como corrigir |
|---|---|---|---|
| Skeuomorfismo | `expo-image` para textura, Skia (`Shader`, `ImageShader`) para relevo, `expo-haptics` no clique | textura em tudo, inclusive no corpo de texto; botão com relevo e lista chapada | relevo só no controle que imita o objeto; o resto do app plano |
| Flat | `StyleSheet` + tokens | link igual a texto, botão sem fundo nem borda, ícone tocável sem área | dar significante: fundo ou borda no botão, cor de link, área 44pt/48dp |
| Material | `@expo/ui/jetpack-compose` (`Host`, `useMaterialColors`), Paper, tokens M3 | sombra de iOS no Android, ripple ausente | elevação por tom (`modo-escuro.md`), ripple nativo |
| Neumorfismo | `boxShadow` com 2 sombras (New Arch; outset Android 9+, inset Android 10+) | controle só com sombra; toggle cujo "ligado" é sombra para dentro | borda ou fill com 3:1, estado por cor + ícone + rótulo; ou trocar de estilo |
| Glassmorphism | `expo-blur` (Android com `BlurTargetView`), `GlassView` no iOS (`vidro-e-blur.md`) | blur sem borda, texto cinza sobre vidro, vidro sobre vidro | blur mais alto sobre fundo agitado, borda translúcida, contraste medido no pior fundo, fallback sólido |
| Liquid Glass | `NativeTabs`, `expo-glass-effect` (`liquid-glass.md`) | vidro em card de conteúdo; refração falsa com PNG | vidro só na navegação; conteúdo em material padrão (HIG) |
| Claymorphism | `boxShadow: 'inset -6px -6px 12px ..., inset 6px 6px 12px ..., 8px 12px 24px ...'` | massinha em tabela ou formulário denso | restringir a ilustração, mascote e card de destaque |
| Neo-brutalismo | `borderWidth: 2-3`, `boxShadow: '4px 4px 0 #000'` (sem blur), fonte display | sombra preta em todos os elementos, 5 cores fortes | 2 a 3 cores, sombra só no que é ação, corpo de texto neutro (NN/g) |
| Bento | `flexWrap` ou grid calculado com `useWindowDimensions`; widgets como referência | todos os blocos do mesmo tamanho (vira AV03) | tamanho do bloco = prioridade da tarefa; máx. 1 bloco "herói" |
| Mesh / aurora | `expo-mesh-gradient` 58.0.4 (`MeshView`: `columns`, `rows`, `points`, `colors`; iOS, Android e tvOS; `mask` só iOS). Animado: Skia (`Patch`, `Vertices`, `Shader` com SkSL) com valor compartilhado | mesh atrás de parágrafo; gradiente roxo-azul sem marca (AV01); loop sem Reduce Motion | mesh em área sem texto denso ou com scrim; cores da marca em OKLCH (`oklch.py`); pausar com Reduce Motion |
| Espacial | Reanimated (escala no press), `expo-sensors` para parallax, sombras em camadas com `boxShadow` | tudo flutua; parallax sem desligar | profundidade em 2 a 3 níveis com função; parallax off com Reduce Motion |
| Mínimo monocromático | tokens semânticos + escala tipográfica (`tokens-e-temas.md`) | "cinza sobre cinza", ação primária sem destaque | um acento só para ação e estado, contraste 4,5:1 no texto secundário |

Notas de plataforma que pegam:
- `filter` do RN: no iOS só `brightness` e `opacity`; `blur` e `dropShadow` só Android 12+. Glow e blur "do CSS" não atravessam.
- `backgroundImage` aceita `linear-gradient()` e `radial-gradient()` em sintaxe web. Para gradiente estático, dispensa lib.
- Sombras antigas (`shadowColor`/`elevation`) desenham diferente em cada plataforma; `boxShadow` unifica na New Architecture.
- Reduce Transparency: `AccessibilityInfo.isReduceTransparencyEnabled()` + evento `reduceTransparencyChanged` (iOS). Reduce Motion: `isReduceMotionEnabled()`.

### Armadilhas (estilos)

| Sintoma | Causa | Correção |
|---|---|---|
| Usuário não acha o botão na tela "limpa" | flat sem significante | fundo ou borda no primário, cor de link, área de toque |
| Toggle neumórfico parece igual ligado e desligado | estado só por sombra interna | cor de fill + ícone + rótulo; medir 3:1 |
| Texto some numa parte do card com mesh | contraste varia ponto a ponto | medir no ponto mais claro e no mais escuro (`contrast.py`), ou scrim |
| Sombra bonita no iPhone, chapada no Android | `shadow*` é só iOS, `elevation` é outra coisa | `boxShadow` (New Arch) |
| Brutalismo "infantil" em app de banco | estilo de marca jovem em categoria de confiança | trocar por mínimo monocromático; brutalismo só em campanha |
| Clay e 3D misturados com ícone de linha | dois sistemas de ícone | um sistema por app; 3D só em ilustração (Airbnb fez o set inteiro in-house) |

## 2. Como os apps de ofício são feitos e julgados

### 2.1 O que eles fazem de específico

| App | O que faz (verificado) | Lição para Expo/RN | Fonte |
|---|---|---|---|
| Linear (iOS) | tab bar própria que expande além de 5 itens; material = blur gaussiano + gradiente sutil + brilho especular por shader; **sem refração**, porque "refraction can make dense professional interfaces harder to read"; contorno sólido com Increase Contrast; blur variável na borda de rolagem | em app denso, legibilidade vence efeito; todo material tem modo de alto contraste | linear.app/blog/linear-liquid-glass |
| Linear (base) | app nativo Swift/Kotlin, SwiftUI na maior parte; "velocidade percebida" é o elogio mais citado | em RN, a régua é: toque responde em 100 a 150 ms, lista sem jank | linear.app/mobile; HN (já em `15`) |
| Things 3 | Magic Plus: arrastar o "+" para inserir a tarefa no ponto da lista; ADA 2017 (2º prêmio) | uma interação assinatura, bem resolvida, vale mais que dez efeitos | macstories.net (review Things 3) |
| Duolingo | personagens em state machine do Rive; boca sincronizada pelo timing do áudio do exercício | personagem e mascote em Rive com inputs nomeados, não vídeo nem GIF | blog.duolingo.com/world-character-visemes |
| Airbnb (2025) | redesign com iconografia 3D animada, feita pelo time interno, construída ao longo de anos | 3D só funciona como sistema próprio; ícone 3D de banco de imagem é slop | news.airbnb.com (2025 Summer Release); itsnicethat.com |
| Nubank | NuDS: tokens, temas e modos; 80% das telas em server-driven UI; troca de tema numa sprint | tokens semânticos desde o dia 1 fazem o redesign custar semanas, não trimestres | figma.com/customers (Nubank) |
| Revolut (Revolut 10) | home personalizável, o usuário fixa os produtos que usa; parte da comunidade reclamou de não poder voltar | personalização reduz ruído, mas mudança grande sem transição gera rejeição (Weber, H42) | financemagnates.com; community.revolut.com [data do lançamento não confirmada] |
| Robinhood | removeu o confete do primeiro trade em 2021 depois que regulador de Massachusetts citou gamificação | celebração em decisão de risco (investir, apostar, crédito) é risco regulatório e ético | cnbc.com (31/03/2021) |
| Tide Guide (ADA 2026, Visuals) | gráficos de tela cheia legíveis, animações próprias, widgets que poupam um passo, paleta que acompanha o céu do dia | dado bem desenhado é o visual; widget faz parte da experiência | developer.apple.com/design/awards |
| Moonlitt (ADA 2026, Interaction) | "best-in-class Liquid Glass integration", onboarding fácil, roda até no Vision Pro | adotar a plataforma direito é prêmio, não limitação | idem |
| Guitar Wiz (ADA 2026, Inclusivity) | VoiceOver guia afinação e acordes; Dynamic Type, Increase Contrast, Differentiate Without Color | acessibilidade é critério de prêmio, não checklist final | idem |
| grug (ADA 2026, Delight) | traço desenhado à mão até na status bar e nas release notes; sem login, sem nada extra | personalidade consistente em todo canto, inclusive no que ninguém olha | idem |
| Apple Fitness | anéis de atividade com regra própria de uso na HIG | métrica com forma própria vira marca; não copie os anéis (a HIG restringe) | HIG Activity rings |

Strava, Headspace e Cash App: sem fonte aberta com detalhe de design nesta pesquisa `[não verificado]`. Arc Search foi finalista (não vencedor) do ADA 2024, categoria Interaction.

### 2.2 O que o júri do ADA elogia (2025 e 2026)

Padrão nos textos: (1) adoção correta da plataforma (Liquid Glass, widgets, Vision Pro); (2) dado apresentado com polimento (Tide Guide); (3) acessibilidade profunda, não superficial (Guitar Wiz, Speechify 2025); (4) uma ideia clara e simples executada até o fim (grug, CapWords 2025: "aprenda o nome de uma coisa tirando foto"); (5) ferramenta que dá poder sem complexidade (Play, Innovation 2025: "incredibly approachable prototyping"). Efeito visual isolado não aparece como motivo de prêmio.

### 2.3 Como conduzir uma crítica de design (para o agente e para o time)

Base NN/g (design critiques): papéis de apresentador, críticos, facilitador e relator; objetivo e escopo combinados antes; comentário amarrado ao objetivo da tela ("não gostei da cor" vira "a cor do alerta compete com o CTA?"); pontos fortes e fracos; não resolver na hora; sessão curta e recorrente.

Roteiro do agente, em 6 passos, sempre no aparelho ou no print real:
1. **Objetivo e público** da tela em uma frase (fase 0 da skill).
2. **Teste do olhar semicerrado**: borre o print. O que aparece primeiro tem que ser a tarefa principal.
3. **Pior conteúdo**: nome longo, valor com centavos, lista com 0, 1 e 50 itens, fonte no maior tamanho.
4. **Modos do sistema**: escuro, Increase Contrast, Reduce Transparency, Reduce Motion, Android médio.
5. **Lado a lado** com 2 referências da mesma categoria (tabela 2.1 e `reference-apps.csv`).
6. **Pontuar** na rubrica 3 e devolver só o que sobe um nível, com a correção.

Heurísticas de gosto (Refactoring UI, Wathan e Schoger): hierarquia por peso e cor antes de tamanho; comece com espaço demais e tire; menos bordas (separe por espaço, fundo ou sombra); sistema fixo de espaço e tipo definido antes; sombra com duas camadas (uma curta e escura, uma longa e suave). Lei estética-usabilidade (NN/g): bonito faz o usuário perdoar erro de usabilidade no teste, então meça tarefa, não opinião (H33).

### Armadilhas (julgamento)

| Sintoma | Causa | Correção |
|---|---|---|
| Crítica vira lista de gosto ("deixa mais moderno") | sem objetivo combinado | amarrar cada comentário ao objetivo da tela e a uma linha da rubrica |
| "Premium" virou efeito em toda tela | confundir premium com ornamento | o ADA premia plataforma, dado e acessibilidade; corte efeito que não serve à tarefa |
| Benchmark só com Dribbble | referência que nunca foi usada por ninguém | app publicado na loja, com review ou prêmio (`10`) |
| Redesign rejeitado pela base | mudança total sem transição (Revolut) | mudar em passos, manter o caminho antigo por um tempo |

## 3. Rubrica "esse app é premium?" (0 a 3 por critério)

Escala: 0 = ausente ou quebrado; 1 = existe mas inconsistente; 2 = consistente; 3 = nível de referência. Total sobre 36. Faixas `[estimado: calibração da skill, não estudo]`: até 15 genérico, 16 a 25 sólido, 26 a 31 premium, 32+ referência de categoria. Pontue só o que viu; o que não deu para ver é `n/a`, nunca 3.

| # | Critério | 0 parece | 3 parece | Como subir um nível |
|---|---|---|---|---|
| 1 | Hierarquia | 3 ou mais coisas gritando, CTA perdido | 1 foco por tela, o olhar semicerrado acha a tarefa | rebaixar o secundário por cor e peso; 1 primário por tela |
| 2 | Tipografia | tamanhos soltos (13, 15, 17), uma fonte sem escala | escala de 4 a 6 passos, números tabulares, Dynamic Type sem quebrar | escala no token; `fontVariant: ['tabular-nums']`; testar no maior tamanho |
| 3 | Cor e contraste | hex na tela, texto secundário abaixo de 4,5:1 | tokens semânticos, claro, escuro e alto contraste medidos | `contrast.py` em cada par; tokens (`tokens-e-temas.md`) |
| 4 | Espaço e ritmo | padding diferente por tela, elementos colados | grade de 4/8, menos espaço dentro do grupo que entre grupos | escala de espaço; aplicar proximidade (H39) |
| 5 | Significantes | não dá para saber o que é tocável | todo tocável parece tocável e tem 44pt/48dp | fundo ou borda no botão, estado pressed, área de toque |
| 6 | Estados | só caminho feliz | loading fiel, vazio que ensina, erro com saída, offline com cache | os 8 estados (`arquitetura-de-ux.md`) |
| 7 | Motion | nenhuma resposta ao toque, ou bounce em tudo | resposta em 100 a 150 ms, spring interrompível, 1 momento orquestrado, Reduce Motion | tokens de motion (`sistema-de-motion.md`); cortar animação de entrada repetida |
| 8 | Háptica e som | nenhum, ou vibra em todo toque | háptico só em seleção e confirmação, junto do visual | `expo-haptics` nos 3 eventos (`06`) |
| 9 | Plataforma | iOS e Android idênticos, vidro custom no Android | Liquid Glass na navegação iOS, M3 Expressive no Android | `NativeTabs`, `@expo/ui`; tirar o que imita a outra plataforma |
| 10 | Coerência de estilo | 2 estilos (clay + flat), 2 sets de ícone, raio igual em tudo | 1 estilo, 1 set de ícones, raio por hierarquia (concêntrico) | tabela 1.1 para escolher; AV03, AV07, AV11 |
| 11 | Velocidade percebida | spinner de tela cheia, layout pula | otimista no reversível, skeleton fiel, nada pula | `useOptimistic`, skeleton com a mesma estrutura (`06`) |
| 12 | Acessibilidade | sem rótulo, quebra com fonte grande | VoiceOver/TalkBack lê na ordem, fonte grande ok, Reduce Transparency e Motion tratados | auditoria da seção 4; Guitar Wiz como régua |

## 4. Ferramentas

### 4.1 Design, prototipagem e motion

| Ferramenta | Melhor para | Sai para o app como | Nota |
|---|---|---|---|
| Figma | sistema, telas, tokens, handoff | specs, variáveis, export | Nubank roda o DS inteiro nele |
| Pencil (`.pen`) | fluxo e tela pelo agente via MCP | frames para comparar (`14`, `21`) | já é o padrão da skill quando o usuário usa |
| Play | protótipo nativo iOS no aparelho | referência de interação | ADA 2025 Innovation |
| ProtoPie | protótipo com sensor, háptica e lógica | referência de interação | ferramenta comercial, sem código de produção |
| Origami Studio (Meta) | protótipo de gesto e física | referência de interação | |
| Rive | animação interativa com state machine (mascote, ícone vivo, onboarding) | `.riv` + `@rive-app/react-native` 0.5.20 (Nitro, substitui `rive-react-native`; RN 0.78+, Expo SDK 53+, `react-native-nitro-modules`) | Duolingo usa; dev build, não Expo Go `[não verificado na doc]` |
| Lottie / LottieFiles | animação linear (sucesso, vazio, loading curto) | JSON + `lottie-react-native` 7.5.2 | tocar uma vez; loop decorativo pausado com Reduce Motion |
| Jitter | motion de UI rápido | exporta Lottie JSON (exportador novo em 10/2024 trata máscara) | |
| Spline | cena 3D | web; runtime para RN `[não verificado]` | em mobile, prefira render estático ou vídeo curto |

Regra: Rive quando a animação reage a estado ou input; Lottie quando só toca; Reanimated quando é a própria UI que se move; Skia quando é desenho (shader, gráfico, mesh animado).

### 4.2 Bibliotecas RN para qualidade visual (npm, 2026-12-11)

| Lib | Versão | Para quê |
|---|---|---|
| `@shopify/react-native-skia` | 2.14.0 (Expo 58 fixa a sua; use `npx expo install`) | shader SkSL (`Shader`, `RuntimeEffect`), `BackdropBlur`, `Patch` e `Vertices` para mesh, gráficos |
| `react-native-reanimated` | 4.8.1 (SDK 58 fixa 4.7.x) | motion na UI thread |
| `expo-mesh-gradient` | 58.0.4 | mesh estático nativo (MeshGradient do SwiftUI no iOS; Android e tvOS com `resolution`) |
| `expo-linear-gradient` | 58.0.4 | gradiente simples (ou `backgroundImage` do RN) |
| `expo-blur` / `expo-glass-effect` | 58.0.6 / 58.0.6 | blur e vidro (`vidro-e-blur.md`, `liquid-glass.md`) |
| `expo-image` | 58.0.19 | imagem com placeholder, transição e cache |
| `react-native-svg` | 15.16.2 | ícone e ilustração vetorial |
| `react-native-unistyles` | 3.9.1 | tema sem re-render (`tokens-e-temas.md`) |
| `@react-native-community/blur` | 4.4.1 (08/2024) | **legado**: sem release há cerca de 28 meses; prefira `expo-blur` |

### 4.3 Auditoria

| Ferramenta | O que mede | Onde |
|---|---|---|
| Accessibility Inspector (Xcode) | rótulos, ordem, contraste e auditoria automática no simulador | developer.apple.com/documentation/accessibility/accessibility-inspector |
| Accessibility Scanner (Google) | área de toque, contraste, rótulo, no aparelho Android | Play Store `com.google.android.apps.accessibility.auditor` |
| `scripts/contrast.py` / WebAIM Contrast Checker | razão de contraste texto (4,5:1) e não-texto (3:1) | skill / webaim.org/resources/contrastchecker |
| React Native DevTools | componentes, profiler de render (re-render em animação) | reactnative.dev/docs/react-native-devtools |
| `simctl ui` e Instruments | fonte grande, escuro, contraste, jank (`18`) | Xcode |

### 4.4 Repos abertos de alto ofício (GitHub, conferidos em 2026-12-11)

| Repo | Estrelas / último push | Por que ler |
|---|---|---|
| Uniswap/interface (`apps/mobile`, `packages/ui`) | 5.542 / 2026-11-24 | carteira em Expo 57 + RN 0.86 + Reanimated 4.5 + Skia 2.2; UI compartilhada web e mobile |
| artsy/eigen | 3.793 / 2026-12-11 | Expo 58 + RN 0.88; DS em pacote próprio (`@artsy/palette-mobile`); imagem como protagonista |
| gunnartorfis/sonner-native | 1.369 / 2026-12-08 | toast com swipe e animação bem resolvidos (port do sonner de Emil Kowalski) |
| nandorojo/burnt | 1.561 / 2025-12-15 | toast e alerta nativos (SPIndicator no iOS) |
| heroui-inc/heroui-native | 3.736 / 2026-12-10 | UI kit RN atual (já em `ui-libraries.csv`) |
| rainbow-me/rainbow | 4.404 / 2026-12-11 | motion e Skia em produção (já em `reference-apps.csv`) |
| wcandillon/can-it-be-done-in-react-native | 4.192 / 2025-05-19 | receitas de Skia e gesto; **parado há 19 meses**, confira versões antes de copiar |
| Shopify/react-native-skia (`apps/docs/content/docs`) | 8.810 / 2026-12-09 | doc de `backdrop-filters`, `shapes/patch`, `shapes/vertices`, `shaders/*` |

Descartados: `enzomanuelmangano/demos` virou Rust/WebGPU (não é mais referência RN pura); `status-im/status-mobile` arquivado.

### Armadilhas (ferramentas)

| Sintoma | Causa | Correção |
|---|---|---|
| Animação do Rive não roda no Expo Go | runtime Nitro com código nativo | dev build |
| Lottie em loop drena bateria e ignora Reduce Motion | `autoPlay loop` sem checar acessibilidade | tocar uma vez; com Reduce Motion, mostrar o frame final |
| Mesh animado trava a lista | `points` animados por estado React (re-render por frame) | Skia com valor compartilhado, ou mesh estático |
| Protótipo encantou, app ficou diferente | protótipo em ferramenta sem as limitações do RN | conferir cada efeito nas tabelas 1.2 e `17` antes de prometer |

## Fontes (consultado em 2026-12)

- NN/g: flat-ui-less-attention-cause-uncertainty; flat-design-long-exposure; glassmorphism; neobrutalism; skeuomorphism; design-critiques; aesthetic-usability-effect (nngroup.com/articles/...)
- W3C, Non-text Contrast 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast · Axess Lab, neumorfismo acessível: https://axesslab.com/neumorphism/ (bloqueia fetch; lido via busca)
- Claymorphism, Malewicz: https://hype4.academy/articles/design/claymorphism-in-user-interfaces
- Apple HIG Materials (JSON): https://developer.apple.com/tutorials/data/design/human-interface-guidelines/materials.json · Activity rings: .../activity-rings.json
- Apple Design Awards 2026, 2025, 2024: https://developer.apple.com/design/awards/ (/2025/, /2024/)
- RN View Style Props (boxShadow, filter, backgroundImage, mixBlendMode): https://reactnative.dev/docs/view-style-props · AccessibilityInfo: https://reactnative.dev/docs/accessibilityinfo
- expo-mesh-gradient: https://docs.expo.dev/versions/latest/sdk/mesh-gradient/ · Skia docs no repo: https://github.com/Shopify/react-native-skia/tree/main/apps/docs/content/docs
- Rive RN: https://rive.app/docs/runtimes/react-native/react-native · Jitter Lottie: https://jitter.video/changelog/2024-10-30-new-lottie-exporter/
- Linear: https://linear.app/blog/linear-liquid-glass ; https://linear.app/mobile · Things 3: https://www.macstories.net/reviews/things-3-beauty-and-delight-in-a-task-manager/
- Duolingo: https://blog.duolingo.com/world-character-visemes/ · Airbnb: https://news.airbnb.com/product-releases/airbnb-2025-summer-release/
- Nubank: https://www.figma.com/customers/nubank-design-system-accessible-experiences-with-figma/ · Robinhood: https://www.cnbc.com/2021/03/31/robinhood-gets-rid-of-confetti-feature-amid-scrutiny-over-gamification.html
- Revolut 10: https://www.financemagnates.com/fintech/revolut-10-new-features-aim-to-simplify-financial-tasks/
- Refactoring UI (livro, Wathan e Schoger): https://refactoringui.com
- npm registry e GitHub API (versões, estrelas, último push) em 2026-12-11
- Não consultados (exigem login): Mobbin, Page Flows.
