# Arquitetura de UX: estrutura antes do pixel

Vidro, motion e tema não salvam um app com a estrutura errada. Este arquivo decide **o que existe, onde mora e como se chega lá**. Os timings de loading, skeleton, optimistic e o empty state básico estão em `06-componentes-premium.md`. Abas dentro de abas e densidade estão em `19-navegacao-e-densidade.md`. Aqui não se repete isso.

## Quando usar / quando não

Usar:
- feature nova com mais de uma tela;
- "tem coisa demais nessa tela";
- app que cresceu por acúmulo;
- antes de qualquer redesenho de navegação;
- antes de adotar `NativeTabs` (as abas viram estrutura fixa).

Não usar:
- ajuste numa tela que já está no lugar certo (`09-estabilidade-de-tela.md`). Mexer na IA para resolver um problema visual é scope creep.

## Passo 1: inventário de objetos e tarefas

Liste os **substantivos** (pedido, cliente, veículo, mensagem) e os **verbos** (criar, filtrar, aprovar). Para cada substantivo, anote a frequência de acesso e quem acessa. As regras:
- **Destino de topo** = substantivo frequente e independente. Ficam 3 a 5: a HIG diz "fewer tabs", o M3 usa 3 a 5 e o `NativeTabs` limita o Android a 5.
- **Verbo não é aba.** A HIG diz "Use a tab bar to support navigation, not to provide actions". A ação vai em toolbar (`Stack.Toolbar`), botão primário ou FAB no Android.
- **Agrupamento incerto se valida** com card sorting ou teste de árvore antes de virar código. A NN/g recomenda isso para disclosure em 3 ou mais níveis.

## Passo 2: escolher o modelo de navegação

| Situação | Modelo | Em Expo Router | Regra verificada |
|---|---|---|---|
| 3 a 5 seções pares, troca frequente, cada uma guarda o próprio estado | Abas | `NativeTabs`, com uma `Stack` dentro de cada aba | A tab bar fica visível ao navegar (só um modal cobre). Não desabilite nem esconda aba sem conteúdo: explique o vazio (HIG) |
| Hierarquia lista → detalhe → subdetalhe | Stack | `Stack` nativo | Até 2 níveis de disclosure. Com 3 ou mais, simplifique (NN/g) |
| Tarefa curta e autocontida (filtrar, escolher, confirmar) | Sheet | `presentation: 'formSheet'` + `sheetAllowedDetents` | Uma sheet por vez. Fluxo longo ou de várias etapas vai para modal em tela cheia (HIG) |
| Tarefa longa e focada (criar pedido em etapas, editar mídia) | Modal em tela cheia | `presentation: 'fullScreenModal'` ou `'modal'` | Com saída explícita (Cancelar e Concluir) |
| Mais de 5 seções, uso raro, admin ou painel | Sidebar (tablet) ou "Mais" | iOS 27: `preferredPlacement="sidebar"`. Drawer só como secundário | Menu escondido: usado em 57% dos casos contra 86% do combo, e 15% mais lento no mobile (NN/g, 2016) |
| Busca é tarefa central | Aba de busca | `NativeTabs.Trigger role="search"` | No iOS 26+ fica separada na tab bar |
| Conteúdo persistente acima das abas (player, pedido em andamento) | Bottom accessory | `NativeTabs.BottomAccessory` | O estado fica fora do componente (`liquid-glass.md`) |

Limites do `NativeTabs` que afetam a IA (doc do Expo):
- abas estáticas: adicionar ou esconder com o app aberto remonta e zera o estado;
- não aninha `NativeTabs` em `NativeTabs`;
- máximo de 5 no Android;
- no iPad e no Vision Pro a posição muda.

## Receita: esqueleto de rotas que já nasce certo

```
app/
  _layout.tsx            // Stack raiz: abas + modais e sheets globais
  (tabs)/_layout.tsx     // NativeTabs: 3 a 5 Triggers estáticos
  (tabs)/pedidos/_layout.tsx  // Stack da aba (guarda a pilha ao trocar de aba)
  (tabs)/pedidos/index.tsx
  (tabs)/pedidos/[id].tsx
  filtro.tsx             // sheet: presentation 'formSheet'
  novo-pedido/_layout.tsx    // fluxo longo: modal em tela cheia com Stack própria
```

```tsx
// app/_layout.tsx
import { Stack } from 'expo-router';
export default function Root() {
  return (
    <Stack>
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="filtro" options={{ presentation: 'formSheet', sheetAllowedDetents: [0.5, 1], sheetGrabberVisible: true }} />
      <Stack.Screen name="novo-pedido" options={{ presentation: 'fullScreenModal', headerShown: false }} />
    </Stack>
  );
}
```

## Passo 3: sistema de estados por região de dados

Uma tela tem várias regiões (header de resumo, lista, recomendações). Cada região declara os estados abaixo. É assim que a tela deixa de ser "caminho feliz".

| Estado | O que mostrar | Erro comum |
|---|---|---|
| Primeira carga | placeholder fiel ao layout (os timings estão em `06`). A HIG diz "Show something as soon as possible" | spinner de tela cheia escondendo o que já se sabe (título, filtros) |
| Recarga, com dado em mãos | **o conteúdo antigo** + indicador discreto (pull-to-refresh, barra fina) | voltar ao skeleton e apagar o que o usuário lia |
| Vazio de primeiro uso | o que vai aparecer ali + 1 ação. No iOS, `ContentUnavailableView` do `@expo/ui/swift-ui` | o mesmo texto para "nunca teve" e "filtro sem resultado" |
| Vazio por filtro ou busca | o filtro ativo + "limpar filtro" | mandar criar item quando o problema é o filtro |
| Erro recuperável | a mensagem na região + "tentar de novo", e o resto da tela vivo | um modal de erro que bloqueia a tela inteira |
| Parcial | as regiões que carregaram aparecem, a que falhou mostra o próprio erro | tudo ou nada |
| Offline / desatualizado | o dado em cache com "atualizado há X" | esconder o cache e mostrar erro |
| Sem permissão | o motivo + como pedir acesso | a aba ou o botão some sem explicação (a HIG pede explicar) |

## Passo 4: progressive disclosure e performance percebida

- **Na tela inicial, poucas opções e as mais frequentes.** A NN/g lembra: "the very fact that something appears on the initial display tells users that it's important".
- **O acesso ao avançado é visível e rotulado com o que tem lá.** Em mobile, a sheet é o 2º nível natural. O 3º nível é sinal de excesso.
- **Ação reversível é otimista** (`06`). Ação destrutiva ou cara (pagar, enviar) mostra progresso e o resultado real.
- **O que o usuário já informou não volta a ser pedido.** Prefira lembrar o último filtro e a última seleção a deixar a tela "limpa".
- **Durante a espera, o resto do app continua usável** (HIG Loading: "Let people do other things").

## Checklist da proposta de tela

- [ ] Inventário: os substantivos e verbos da feature, e onde cada um mora (aba, stack, sheet, modal).
- [ ] Nenhuma aba é ação. Nenhuma aba some conforme o estado. São de 3 a 5 abas.
- [ ] Profundidade de 2 níveis ou menos a partir da aba para as tarefas frequentes.
- [ ] Uma sheet por vez. Fluxo de várias etapas não está em sheet.
- [ ] Tabela de estados preenchida por região: primeira carga, recarga, os dois vazios, erro, parcial, offline e permissão.
- [ ] Deep link e push abrem o detalhe com caminho de volta coerente (testar no app rodando).
- [ ] Mapa de rotas (`app/`) anexado à proposta quando ela muda a navegação.

## Armadilhas

| Sintoma | Causa | Correção |
|---|---|---|
| Aba "+" ou "Novo" na tab bar | verbo tratado como destino | Ação na toolbar ou FAB. Destaque de destino com `prominent` (iOS 27) |
| O usuário "se perde" ao voltar de um detalhe aberto em outra aba | pilha única para tudo | Uma `Stack` por aba |
| A tab bar some no detalhe | `hidden` no detalhe ou tela fora da aba | A tab bar fica visível (HIG). Só um modal cobre |
| Sheet abre sheet | sheet usada como navegação | O 2º passo vira push dentro da sheet (`Stack` na sheet) ou modal em tela cheia |
| Menu hambúrguer com as 4 seções principais | modelo herdado da web | Abas: o menu escondido é menos usado e mais lento (NN/g) |
| Tela pisca para skeleton a cada foco | refetch apaga o cache | Recarga mantém o conteúdo e mostra um indicador discreto |
| "Nenhum item" com filtro ativo | um vazio só | Separe vazio de primeiro uso de vazio por filtro |
| As abas mudam depois do login e o app "reseta" | abas dinâmicas no `NativeTabs` | Layout de abas fixo por papel, decidido antes de montar |

## Fontes (consultado em 2026-12)

- HIG Tab bars: https://developer.apple.com/design/human-interface-guidelines/tab-bars
- HIG Sheets: https://developer.apple.com/design/human-interface-guidelines/sheets
- HIG Loading: https://developer.apple.com/design/human-interface-guidelines/loading
- Adopting Liquid Glass, Navigation (hierarquia clara, sidebar adaptável): https://developer.apple.com/documentation/technologyoverviews/adopting-liquid-glass
- NN/g Progressive Disclosure (Nielsen, 2006): https://www.nngroup.com/articles/progressive-disclosure/
- NN/g Hamburger Menus (Pernice e Budiu, 2016): https://www.nngroup.com/articles/hamburger-menus/
- Expo Router Native tabs (limitações, bottom accessory, prominent, sidebar): https://docs.expo.dev/router/advanced/native-tabs/
- Expo Router Modals (formSheet, detents, tipos de presentation): https://docs.expo.dev/router/advanced/modals/
- `@expo/ui` SwiftUI (`ContentUnavailableView` presente em `@expo/ui@58.1.1/build/swift-ui/`): https://docs.expo.dev/versions/latest/sdk/ui/swift-ui/
