# Componentes premium

"App premium" não é efeito. É o componente certo para o tempo certo, com todos os estados desenhados e motion que responde ao usuário. A tabela-base é `data/components.csv` (C01 a C20). Consulte com `python3 scripts/search.py "<tema>" --domain components`.

## Todo componente proposto traz os estados

default, pressed, disabled, loading, error, empty (quando for lista) e success (quando for ação).

Proposta sem os estados é esboço. O maior vício de UI gerada por IA é desenhar só o caminho feliz.

## Loading: a receita

| Tempo esperado | Indicador | Fonte |
|---|---|---|
| < 1s | nenhum (indicador piscando atrapalha) | NN/g response times |
| 1 a 2s | spinner local no elemento que carrega | NN/g skeleton screens |
| 2 a 10s, página inteira com layout conhecido | skeleton **estático** e fiel ao layout final | NN/g skeleton screens |
| > 10s | barra de progresso com estimativa | NN/g response times |
| Ação reversível (like, favoritar, marcar item como feito) | optimistic UI: mostra o resultado antes da resposta e reverte se falhar | react.dev useOptimistic |

Contraponto honesto: no estudo da Viget (2017, n=136), o skeleton teve o pior tempo percebido. Skeleton não é bala de prata. Ele funciona quando é fiel ao layout e quando o carregamento é de página inteira.

Não achamos estudo que compare shimmer com skeleton estático. Se propuser shimmer, é opinião.

Na prática em RN: um componente de skeleton que recebe a mesma estrutura da tela final. Assim, quando o dado chega, nada pula (sem layout shift).

## Bottom sheet

- **Quando:** interação curta e contextual (filtrar, escolher, confirmar, ajustar um valor).
- **Regras** (NN/g, https://www.nngroup.com/articles/bottom-sheet/):
  - Botão Fechar visível: só o grab handle deixa dúvida sobre o swipe.
  - O Voltar do Android fecha a sheet.
  - Não empilhar sheets.
  - Não usar sheet no lugar de um fluxo de várias páginas.
- **Como construir** (nativo de cada plataforma, lib, gesto, rubber band e oráculo): receita R3 de `visual/motion-catalogo.md`, a única.

## Bibliotecas

Antes de citar uma lib, confira versão, risco e o que o SDK fixa em `data/ui-libraries.csv` (o dono da lista); o julgamento de qual escolher está em `15-comunidade-e-ecossistema.md` §3.

## Motion e gestos

Princípios e tokens em `visual/sistema-de-motion.md`; padrões e receitas em `visual/motion-catalogo.md`; versão e risco de cada lib (Reanimated, Gesture Handler, Skia, moti) em `data/ui-libraries.csv`. A regra daqui: um único momento orquestrado por tela; entrada animada em toda seção é tell de IA (AV08).

## Haptics

Só em confirmação (tarefa concluída, pagamento feito) e em seleção (picker, toggle). Um estudo com 92 pessoas mostrou que quase metade prefere digitar sem feedback, e o feedback não melhorou velocidade nem precisão. Vibrar em todo toque irrita.

`expo-haptics`: `notificationAsync` para sucesso e erro, `selectionAsync` para seleção, `performAndroidHapticsAsync` no Android.

## Empty state e primeiro uso

- **Empty state** (NN/g): comunica o status, ensina o que aparece ali e oferece uma ação direta. Área em branco nunca.
- **Onboarding:** tutorial em carrossel não melhorou o desempenho nos testes da NN/g. Prefira dica contextual no momento da ação.

## Padrões por domínio

Padrões por domínio: veja `data/reference-apps.csv` filtrando por categoria (método em `references/10-benchmark-mercado.md`).
