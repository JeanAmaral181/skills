# Tipografia, layout e ofício de interação

Para julgar texto, número, espaço e toque numa tela de app Expo/React Native ou de painel web, e para ensinar a correção com código. Os tipos e props foram conferidos no React Native 0.86 instalado (`Text.d.ts`, `StyleSheetTypes.d.ts`, `Pressable.d.ts`), no TanStack Query 5.101 e no react-native-safe-area-context 5.7, consultados em 2026-12. Para RN 0.88 / SDK 58, confira as mesmas props no `node_modules` do projeto. **[prática]** = regra de ofício sem número oficial. **[não verificado]** = não consegui confirmar na fonte.

Motion (stagger, interrupção, shared element) só aparece aqui como achado. Os tokens e o código ficam em `visual/sistema-de-motion.md`. OKLCH fica em `visual/detalhes-de-acabamento.md`. Contraste se mede com `scripts/contrast.py`.

## Quando usar
- Auditoria de qualquer tela: rode a lista abaixo depois da rubrica do tipo (`20`). Os achados saem como SC37 a SC50.
- O CEO diz "parece amador", "o número fica pulando", "corta com fonte grande", "o botão é difícil de acertar" ou "o texto fica feio no iPad".
- Ao propor um design system: a escala de tipo, de espaço e de toque sai daqui.

## Auditoria: grep primeiro, print depois
Rode na raiz do app (`src` ou `app`). Cada resultado é suspeita, não achado: abra o arquivo:linha e confirme.
```bash
s(){ grep -rnE --include='*.tsx' --include='*.ts' "$@"; }
s 'allowFontScaling=\{false\}' src                      # P1: texto que ignora a fonte do sistema
s 'fontSize: *[0-9]' src | wc -l                         # muitos tamanhos soltos = sem escala (compare com o arquivo de tokens)
s -l 'R\$|Intl\.NumberFormat|[Cc]ountdown|[Tt]imer' src | xargs grep -L 'tabular-nums'   # número que muda sem largura fixa
s "toFixed\(2\)|replace\(['\"]\.['\"], *['\"],['\"]\)" src   # moeda formatada na mão
s -A3 '<(Pressable|TouchableOpacity)' src | grep -E 'size=\{?(1[0-9]|2[0-3])\b'   # ícone < 24 tocável; confira hitSlop
s '(width|height): *(1[0-9]|2[0-9]|3[0-9])\b' src        # tocável com caixa < 40: candidato a alvo pequeno
s -l 'renderItem' src | xargs grep -L 'numberOfLines'    # lista sem regra de truncamento
s "SafeAreaView.*from 'react-native'" src                # SafeAreaView do core: deprecated, só iOS
s 'padding(Top|Bottom): *(20|24|34|44|47|50|59)\b|StatusBar\.currentHeight' src   # inset chutado
s 'letterSpacing: *-?[0-9]' src                          # tracking manual: só vale em caixa-alta ou display
s "fontWeight: *['\"]?(100|200|300)" src                 # peso fino em texto pequeno
s -l 'useMutation' src | xargs grep -L 'onMutate'         # ação reversível sem resposta otimista (confira se é reversível)
s 'maxFontSizeMultiplier' src                            # zero resultados + barra/aba apertada = vai quebrar no AX5
```
No print, confira com Texto Maior no máximo (iOS: Ajustes > Acessibilidade > Tela e Tamanho do Texto > Texto Maior; Android 14+: fonte em 200%): corte, sobreposição, botão empurrado para fora.

## Escalas de referência (verificadas)
**iOS Dynamic Type, tamanho padrão Large** (pt, tamanho/entrelinha): Large Title 34/41 · Title 1 28/34 · Title 2 22/28 · Title 3 20/25 · Headline 17/22 semibold · Body 17/22 · Callout 16/21 · Subhead 15/20 · Footnote 13/18 · Caption 1 12/16 · Caption 2 11/13. Em xxxLarge o Body vai a 23/29; em AX5, a 53/62 (o Large Title só vai a 60: título cresce menos que corpo). Padrão de texto 17 pt, mínimo 11 pt. Evite Ultralight, Thin e Light.
**Material 3** (sp, tamanho/entrelinha/tracking): Display L 57/64/-0.25 · M 45/52/0 · S 36/44/0 · Headline L 32/40/0 · M 28/36/0 · S 24/32/0 · Title L 22/28/0 · M 16/24/0.15 medium · S 14/20/0.1 medium · Body L 16/24/0.5 · M 14/20/0.25 · S 12/16/0.4 · Label L 14/20/0.1 medium · M 12/16/0.5 medium · S 11/16/0.5 medium.
**Tracking do SF Pro** (pt): 11 → +0.06 · 12 → 0 · 13 → -0.08 · 15 → -0.23 · 17 → -0.43 · 20 → -0.45 · 22 → -0.26 · 24 → +0.07 · 28 → +0.38 · 34 → +0.40. O sistema aplica isso sozinho na fonte do sistema: no RN sem `fontFamily`, **não** some `letterSpacing`. A tabela serve para mockup e como ponto de partida para fonte própria em tamanho de display **[prática]**.
**Entrelinha:** Apple 1,18 a 1,29; M3 de 1,12 (display) a 1,5 (body); Butterick 1,20 a 1,45. Regra: corpo 1,3 a 1,5; título 1,1 a 1,25; quanto maior a fonte, menor a razão (Refactoring UI, "Line-height is proportional"). Três linhas ou mais nunca em entrelinha apertada (HIG). Web: o texto tem que aguentar o usuário forçar 1,5 de entrelinha, 0,12 em de letra e 0,16 em de palavra sem cortar (WCAG 1.4.12).
**Comprimento de linha:** 45 a 90 caracteres com espaços (Butterick); 45 a 75 é a faixa clássica; WCAG 1.4.8 (AAA) pede até 80. No RN, texto corrido em tablet ganha `maxWidth` de ~600 a 680 pt centralizado **[prática]**; no web, `max-width: 65ch`.
**Espaço:** grade de 8 dp para layout e de 4 dp para ícone e texto (Android). Escala de tokens: 4, 8, 12, 16, 24, 32, 48, 64. Margem lateral 16 no iPhone e 16 a 24 no Android **[prática]**.
**Toque:** iOS 44×44 pt (mínimo 28×28); Android 48×48 dp (8 dp entre alvos **[não verificado]**); web 24×24 CSS px no AA (WCAG 2.5.8) e 44×44 no AAA (2.5.5).

## Glossário: o que é, como achar, como corrigir
| Termo | O que é / como achar | Correção no RN | Web |
|---|---|---|---|
| Kerning | Ajuste de pares de letras (AV, To). Ache: título com buraco entre letras, `letterSpacing` em texto minúsculo | Vem da fonte; não há prop. Não aplique `letterSpacing` em minúscula; troque a fonte se o kerning dela for ruim | `font-kerning: normal` (padrão `auto`); Butterick: kerning sempre ligado |
| Centro óptico | O centro que o olho vê fica um pouco acima do geométrico; triângulo de play parece deslocado à esquerda. Ache: ícone de play ou seta "torto" num círculo | Desloque 1 a 2 pt: `transform: [{ translateX: 1.5 }]` no play; texto em botão alto, 1 pt para cima **[prática]** | Igual com `translate` |
| Números tabulares | Algarismos de largura igual. Ache: timer, saldo, contagem ou coluna que "treme" ao mudar | `fontVariant: ['tabular-nums']` (a fonte precisa ter `tnum`; SF e Inter têm) | `font-variant-numeric: tabular-nums` |
| Layout shift | Conteúdo pula depois que algo carrega. Ache: imagem sem tamanho, skeleton de altura diferente, banner que entra empurrando, fonte trocando | `aspectRatio` na imagem, skeleton do mesmo tamanho, espaço reservado, `tabular-nums`, splash até `useFonts` carregar | `width`/`height` no `<img>`, `aspect-ratio`; CLS ≤ 0,1 |
| Tracking | Espaço uniforme entre todas as letras. Ache: caixa-alta apertada, texto corrido com `letterSpacing` | `letterSpacing` em pt. Caixa-alta e versalete: +5 a 12% do tamanho (12 pt → 0,6 a 1,4) (Butterick) | `letter-spacing: 0.06em` |
| Optimistic update | A tela mostra o resultado antes do servidor e desfaz se falhar. Ache: curtir/marcar com spinner | TanStack `onMutate` + rollback (receita 5). Só para ação reversível | Igual |
| Altura-x | Altura da letra minúscula. Fonte de altura-x baixa some em 11 a 13 pt. Ache: legenda e rótulo de aba difíceis de ler | Escolha fonte de altura-x generosa para UI (SF, Roboto, Inter) e deixe a decorativa para título **[prática]** | Igual; `font-size-adjust` compensa o fallback |
| Alvo de toque | Área que aceita o toque. Ache: ícone 16 a 24 tocável sem `hitSlop`, linhas coladas | `hitSlop` até completar 44/48 (receita 3). Não passa da borda do pai | `min-width/min-height: 44px` ou padding |
| Leading | Distância entre linhas de base. Ache: corpo com `lineHeight` = `fontSize`, título de 3 linhas solto | `lineHeight` absoluto por token (o RN escala junto com a fonte no iOS e no Android) | `line-height: 1.5` sem unidade |
| Animação com origem | O que abre cresce a partir de quem abriu (menu sai do botão). Ache: popover que surge do centro | `transformOrigin: 'top right'` + `scale` (RN 0.73+); detalhes em `sistema-de-motion.md` | Radix: `transform-origin: var(--radix-popover-content-transform-origin)` |
| OKLCH | Espaço de cor perceptual. Ache: rampa com saltos de claridade | Hex gerado por `scripts/oklch.py` (RN não lê `oklch()`) | `oklch()` direto |
| Viúva / órfã | Palavra sozinha na última linha de título ou parágrafo. Ache: print com uma palavra solta | Android `textBreakStrategy="balanced"` (padrão `highQuality`); iOS 14+ `lineBreakStrategyIOS="standard"` (padrão `none`) | `text-wrap: balance` (títulos, até 6 linhas no Chromium) e `pretty` (corpo) |
| Safe area | Região fora do notch, da Dynamic Island e da barra de gestos. Ache: `paddingTop: 44`, botão de rodapé sob o indicador de home | `SafeAreaView` ou `useSafeAreaInsets` de `react-native-safe-area-context` (receita 4) | `env(safe-area-inset-bottom)` + `viewport-fit=cover` |
| Stagger | Itens entram em sequência curta. Ache: lista inteira de uma vez ou 20 itens em fila lenta | Atraso só nos primeiros ~8 itens; valores no `sistema-de-motion.md` | Igual |
| Comprimento de linha | Caracteres por linha. Ache: texto de ponta a ponta no iPad ou no painel em 1440 px | `maxWidth` no bloco de texto e `alignSelf: 'center'` | `max-width: 65ch` |
| Affordance | O elemento parece fazer o que faz. Ache: texto tocável sem cor de link, card tocável sem estado pressionado, título azul que não faz nada | `Pressable` com `style={({ pressed }) => ...}`, `android_ripple`, chevron em linha que navega | `:hover`, `:focus-visible`, cursor |
| Combobox | Campo que filtra uma lista e escolhe um valor. Ache: `Picker` com 200 itens, select sem busca | Gatilho + sheet com busca e lista (receita 6). Não há componente nativo pesquisável no RN | APG combobox: `role="combobox"`, `aria-expanded`, `aria-activedescendant`, `listbox`/`option` |
| Animação interrompível | Um toque no meio da animação muda o destino a partir de onde ela está. Ache: botão desabilitado durante a transição, fila de animações | Reanimated `withSpring` reaproveita valor e velocidade; não bloqueie toque (`sistema-de-motion.md`) | CSS `transition` (não `animation`) para estados |
| Progressive disclosure | Mostra o frequente e esconde o avançado atrás de um passo claro, com no máximo 2 níveis (NN/g). Ache: formulário com 20 campos, sendo 15 opcionais | "Mais opções" que expande, sheet secundário | `<details>`, painel lateral |
| Shared element | O mesmo elemento viaja da lista para o detalhe. Ache: só como proposta; no RN depende da versão do Reanimated | `sistema-de-motion.md` (MO39) | View Transitions API |

**Extras que fecham a auditoria**
- **Dynamic Type no RN:** `allowFontScaling` vem ligado; o texto escala pelo multiplicador do Body. `dynamicTypeRamp="largeTitle"` (iOS) faz o título crescer como título, ou seja, menos. `allowFontScaling={false}` só em texto que não é texto (logotipo, número dentro de gráfico).
- **Teto de escala:** `maxFontSizeMultiplier` (null herda; 0 = sem teto; ≥1 = teto) só onde o espaço é fixo: rótulo de aba, badge, botão de barra. Para isso, 1,3 a 1,5 **[prática]**; corpo e título nunca têm teto. A Apple diz que título de aba não precisa crescer e que o conteúdo é a prioridade. No Android 14+, a escala vai a 200% e é não linear: fonte grande cresce menos.
- **Formatação numérica:** `Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })` dá `R$ 1.234,50` com espaço **não separável** (U+00A0) [medido no Node]. Crie o formatter uma vez, fora do render. No Hermes, iOS não tem `notation: 'compact'` nem `signDisplay`, e `formatToParts` existe só no Android (doc do Hermes; confira na sua versão).
- **Truncamento:** `numberOfLines` + `ellipsizeMode`: `tail` para título; `middle` para nome de arquivo, placa ou ID (no Android com mais de uma linha só `tail` funciona). Nunca trunque valor, preço ou ação. Em área com rolagem, prefira quebrar a truncar (HIG). Com fonte grande, empilhe: texto em cima, metadado embaixo.
- **Ícone e texto:** centralize o ícone na altura das maiúsculas, não na caixa da linha. RN: linha com `alignItems: 'center'` e o ícone do tamanho da altura da letra (≈ 0,7 a 0,75 do `fontSize`) **[prática]**; no Android, `includeFontPadding: false` tira o respiro extra da fonte. Web: `text-box: trim-both cap alphabetic` (Baseline 2026) ou `vertical-align: -0.125em`. SF Symbols já se alinham ao SF.
- **Hierarquia:** no máximo 3 tamanhos por tela (SC15). Diferencie primeiro por peso e cor e só depois por tamanho (Refactoring UI: "Size isn't everything", "De-emphasize to emphasize"). Texto secundário usa token de cor (`labelSecondary`, `onSurfaceVariant`), não opacidade sobre fundo colorido.
- **Densidade:** app de toque fica confortável (linha de 48 a 56, alvo de 44/48). Painel web pode ser compacto (linha de 32 a 40 px) com opção de densidade, sem baixar o alvo abaixo de 24 px **[prática]**.

## Receitas (verificadas nos tipos do RN 0.86)
**1. Texto com escala, tetos e números (um componente, não 300 `fontSize`)**
```tsx
import { Platform, Text, type TextProps } from 'react-native';
const ios = { title: [28, 34], headline: [17, 22], body: [17, 22], footnote: [13, 18], caption: [12, 16] } as const;
const android = { title: [22, 28], headline: [16, 24], body: [16, 24], footnote: [14, 20], caption: [12, 16] } as const;
const ramp = { title: 'title1', headline: 'headline', body: 'body', footnote: 'footnote', caption: 'caption1' } as const;
type Variant = keyof typeof ios;
export function AppText({ variant = 'body', numeric, capped, style, ...rest }:
  TextProps & { variant?: Variant; numeric?: boolean; capped?: boolean }) {
  const [fontSize, lineHeight] = (Platform.OS === 'ios' ? ios : android)[variant];
  return <Text {...rest} dynamicTypeRamp={ramp[variant]}
    maxFontSizeMultiplier={capped ? 1.4 : undefined}          // só em aba, badge, barra
    style={[{ fontSize, lineHeight, fontWeight: variant === 'headline' ? '600' : '400' },
            numeric && { fontVariant: ['tabular-nums'] }, style]} />;
}
```
**2. Preço e timer que não pulam**
```tsx
const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }); // uma vez, fora do componente
<AppText variant="title" numeric accessibilityLabel={`Total ${brl.format(total)}`}>{brl.format(total)}</AppText>
// teste: expect(brl.format(1234.5)).toBe('R$ 1.234,50')
```
**3. Ícone pequeno com alvo de 44/48**
```tsx
const TARGET = Platform.OS === 'ios' ? 44 : 48;
const slop = Math.max(0, (TARGET - 20) / 2);              // ícone de 20 → 12 de cada lado
<Pressable hitSlop={slop} accessibilityRole="button" accessibilityLabel="Fechar" onPress={onClose}
  android_ripple={{ borderless: true, radius: TARGET / 2 }}
  style={({ pressed }) => ({ opacity: pressed ? 0.5 : 1 })}>
  <Ionicons name="close" size={20} />
</Pressable>
// hitSlop não passa da borda do pai: se o pai tem 24 de altura, aumente o pai ou use padding
```
**4. Safe area sem número mágico**
```tsx
import { SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
<SafeAreaView edges={['top']} style={{ flex: 1 }}>{/* conteúdo */}</SafeAreaView>
function BottomBar() {
  const insets = useSafeAreaInsets();
  return <View style={{ paddingBottom: Math.max(insets.bottom, 16), paddingHorizontal: 16 }}>{/* CTA */}</View>;
}
// edges também aceita objeto: { bottom: 'maximum' } usa o maior entre inset e padding (5.x)
```
**5. Ação otimista com rollback (TanStack Query v5)**
```tsx
const qc = useQueryClient();
const toggle = useMutation({
  mutationFn: (id: string) => api.toggleFavorite(id),
  onMutate: async (id) => {
    await qc.cancelQueries({ queryKey: ['items'] });
    const previous = qc.getQueryData<Item[]>(['items']);
    qc.setQueryData<Item[]>(['items'], (old) => old?.map((i) => (i.id === id ? { ...i, fav: !i.fav } : i)));
    return { previous };
  },
  onError: (_err, _id, ctx) => { qc.setQueryData(['items'], ctx?.previous); showToast('Não deu para salvar. Tente de novo.'); },
  onSettled: () => qc.invalidateQueries({ queryKey: ['items'] }),
});
```
Na 5.101, `onMutate(variables, context)` recebe `context.client`, e `onError` recebe o retorno do `onMutate` no 3º argumento. `useQueryClient()` funciona em qualquer v5. A ação precisa ser idempotente no servidor (toque duplo).
**6. Combobox acessível no RN (busca + lista)**
```tsx
<Pressable role="combobox" aria-expanded={open} accessibilityLabel={`Cidade, ${value ?? 'nenhuma'}`} onPress={() => setOpen(true)}>…</Pressable>
<Modal visible={open} animationType="slide" onRequestClose={() => setOpen(false)}>
  <TextInput autoFocus placeholder="Buscar cidade" accessibilityLabel="Buscar cidade" value={q} onChangeText={setQ} />
  <FlatList data={filtered} keyboardShouldPersistTaps="handled" keyExtractor={(c) => c.id}
    renderItem={({ item }) => (
      <Pressable role="option" aria-selected={item.id === value} style={{ minHeight: 48, justifyContent: 'center' }}
        onPress={() => { onChange(item.id); setOpen(false); }}>
        <Text numberOfLines={1}>{item.name}</Text></Pressable>)}
    ListEmptyComponent={<Text>Nada com “{q}”.</Text>} />
</Modal>
// ao filtrar: AccessibilityInfo.announceForAccessibility(`${filtered.length} resultados`)
```
Sheet com `@gorhom/bottom-sheet` também serve. `react-native-element-dropdown` tem busca, mas o último push foi em 2025-01: avalie a manutenção antes. No painel web, use um combobox pronto que siga o APG em vez de montar um.
**7. Título sem viúva e texto com largura de leitura**
```tsx
<Text textBreakStrategy="balanced" lineBreakStrategyIOS="standard" style={{ maxWidth: 640, alignSelf: 'center' }}>{titulo}</Text>
```
```css
h1, h2, .card-title { text-wrap: balance; }   p { text-wrap: pretty; max-width: 65ch; }
.num { font-variant-numeric: tabular-nums; }   .icon { vertical-align: -0.125em; }
```

## Armadilhas
| Sintoma | Causa | Correção |
|---|---|---|
| Texto cortado ou sobreposto com fonte grande | Altura fixa (`height: 44`) em volta de texto que escala | `minHeight` e padding; o RN escala `lineHeight`, mas não a caixa |
| Alguém "resolve" o corte com `allowFontScaling={false}` | Atalho que exclui quem precisa de letra grande | Layout que empilha + teto só em aba e badge |
| Saldo e timer tremem a cada segundo | Algarismos proporcionais (padrão do SF) | `fontVariant: ['tabular-nums']` |
| `tabular-nums` não faz efeito | A fonte própria não tem `tnum`, ou o arquivo foi gerado sem ele **[não verificado por fonte]** | Teste no aparelho; troque a fonte dos números |
| Teste de moeda falha com "R$ 1.234,50" igual na tela | O espaço do Intl é U+00A0 | Compare com ` ` ou normalize no teste |
| `notation: 'compact'` sai errado só no iPhone | O Hermes no iOS não implementa (doc do Hermes) | Formate na mão ou confira na versão do Hermes |
| `hitSlop` não pega o toque | Área além da borda do pai, ou irmão por cima | Aumente o pai ou use padding no próprio `Pressable` |
| Conteúdo sob o notch só no Android | `SafeAreaView` do core é só iOS e deprecated | `react-native-safe-area-context` |
| Título de 2 linhas com uma palavra solta | Quebra gulosa padrão | `balanced` / `standard` / `text-wrap: balance` |
| Texto ligeiramente fora do centro no botão Android | Padding de fonte | `includeFontPadding: false` + `textAlignVertical: 'center'` |
| Caixa-alta apertada e "barata" | Sem tracking | +5 a 12% em caixa-alta; nunca em minúscula |
| Like volta sozinho e o usuário não sabe | Rollback sem aviso | Toast curto no `onError` |
| Fonte "pisca" ou o layout pula ao abrir | Splash escondida antes de `useFonts` carregar | `SplashScreen.preventAutoHideAsync()` até a fonte carregar |

## Fontes (consultado em 2026-12)
Apple HIG Typography, com as tabelas de Dynamic Type e de tracking (mudança de 16/12/2025: pesos enfatizados): https://developer.apple.com/design/human-interface-guidelines/typography · Apple HIG Accessibility (44×44, mínimo 28×28): https://developer.apple.com/design/human-interface-guidelines/accessibility · Apple HIG Buttons: https://developer.apple.com/design/human-interface-guidelines/buttons · Material 3 type scale (tokens do Compose `TypeScaleTokens.kt`): https://github.com/androidx/androidx/blob/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/TypeScaleTokens.kt e https://m3.material.io/styles/typography/type-scale-tokens · Android grids and units (8 dp/4 dp): https://developer.android.com/design/ui/mobile/guides/layout-and-content/grids-and-units · Android 48 dp: https://developer.android.com/guide/topics/ui/accessibility/apps · Android 14, escala não linear até 200%: https://developer.android.com/about/versions/14/features · React Native Text: https://reactnative.dev/docs/text · Text style props: https://reactnative.dev/docs/text-style-props · Pressable (hitSlop e a borda do pai): https://reactnative.dev/docs/pressable · react-native-safe-area-context: https://github.com/AppAndFlow/react-native-safe-area-context · TanStack Query optimistic updates: https://tanstack.com/query/latest/docs/framework/react/guides/optimistic-updates · Hermes Intl: https://github.com/meta/hermes/blob/main/doc/IntlAPIs.md · MDN text-wrap: https://developer.mozilla.org/en-US/docs/Web/CSS/text-wrap · MDN font-variant-numeric: https://developer.mozilla.org/en-US/docs/Web/CSS/font-variant-numeric · MDN text-box-trim: https://developer.mozilla.org/en-US/docs/Web/CSS/text-box-trim · WCAG 2.2: 1.4.12 https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html, 2.5.8 https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html, 1.4.8 https://www.w3.org/WAI/WCAG22/Understanding/visual-presentation.html · WAI-ARIA APG Combobox: https://www.w3.org/WAI/ARIA/apg/patterns/combobox/ · Radix Popover (transform-origin): https://www.radix-ui.com/primitives/docs/components/popover · Butterick, Practical Typography: https://practicaltypography.com/line-length.html, /line-spacing.html, /letterspacing.html, /kerning.html · Refactoring UI (só os títulos dos capítulos foram conferidos; o conteúdo do livro é pago): https://www.refactoringui.com/ · NN/g Progressive Disclosure (2006): https://www.nngroup.com/articles/progressive-disclosure/ · NN/g Clickable Elements (2015): https://www.nngroup.com/articles/clickable-elements/ · web.dev CLS: https://web.dev/articles/cls
