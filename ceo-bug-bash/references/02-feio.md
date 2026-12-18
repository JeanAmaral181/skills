# 02. O que o cliente acha feio

Feio é bug pelo oráculo Image (parece amador) ou Product (inconsistente consigo mesmo). Fontes em `_pesquisa.md` §3.

## Inspeção por tela (olhe o print, não o código)
- **Texto:** cortado sem reticências, sobreposto, quebra feia (palavra sozinha na linha), inglês no meio do português, maiúsculas misturadas entre botões iguais, plural errado ("1 itens", "0 item"), acento faltando, erro técnico ("500", "undefined", "Invalid date", "NaN", "null").
- **Números e datas:** dinheiro sem "R$ 1.234,56", ponto decimal, data americana, mês ou dia em inglês, AM/PM, fuso (evento às 3h que era 0h).
- **Layout:** alinhamento torto entre cards iguais, espaçamento diferente para a mesma coisa, conteúdo sob notch/status bar/home indicator, botão atrás do teclado, cartão que estoura com nome longo, ícone desalinhado do texto.
- **Estados:** tela branca antes do conteúdo, pulo de layout quando carrega, spinner eterno, vazio sem explicação nem ação, erro sem caminho de saída, loading que some e volta (flicker).
- **Ruído:** toast a cada toque repetido ("marcada como lida" empilhando), aviso que confirma o óbvio.
- **Texto que mente:** o rótulo contradiz o dado ("6 dígitos" para código com letras, "hoje" para amanhã). Oráculo Claims.
- **Toque:** alvo menor que 44 pt, sem feedback ao tocar, botão que parece desabilitado mas funciona (ou o contrário), coisa com cara de campo que não aceita digitar.
- **Consistência:** o mesmo conceito com nomes diferentes ("cliente"/"usuário", "plano"/"assinatura"), o mesmo botão com cores diferentes, voltar com ícone diferente em cada tela.

## Variações obrigatórias de print
Fonte máxima (`xcrun simctl ui <udid> content_size accessibility-extra-extra-extra-large`), tela pequena (iPhone SE), teclado virtual aberto no último campo de cada formulário (o campo e o Salvar visíveis), dado longo, lista vazia, lista com muitos itens. Fixe a status bar para comparar (`simctl status_bar <udid> override --time 9:41`). Volte a fonte com `content_size large` no fim.
Com fonte máxima, o que mais quebra: título de uma linha com botão ao lado parte no meio da palavra e empurra o botão para fora (cabeçalho com `flexWrap: "wrap"` e `gap`, título com `numberOfLines={1} adjustsFontSizeToFit`); modal com `statusBarTranslucent` e card que cresce com o texto põe o X sob a barra de status (padding com os insets de safe area).

## O que ler no código (o scanner não pega)
- `Text` com nome de pessoa sem `numberOfLines` em card e linha de lista.
- Largura/altura fixas em container com texto (quebra com fonte grande).
- `toFixed` ou concatenação para dinheiro; `format("MMM")` sem locale pt-br.
- `catch (e) { setError(e.message) }`: mensagem crua de rede na tela. Erro de parse do validador (zod) indo para o toast é o caso pior; se o client da API já traduz a mensagem, o `toast.error(err.message)` é falso positivo.
- Iniciais do avatar com `nome.slice(0, 2)` ("JO" em vez de "JS"): primeira letra do primeiro e do último nome; uma palavra só, 2 letras. Regra `initials-first-two-letters`.
- Plural em `accessibilityLabel` ("1 não lidas"): não aparece na tela, só no VoiceOver. Regra `plural-fixed` cobre `${n} não <palavra>s`.
- Lista que recebe item novo no topo (notificações, feed) numa tela que fica montada: FlashList 2 mantém a posição por padrão (`maintainVisibleContentPosition`) e o item novo fica escondido sob o cabeçalho; use `maintainVisibleContentPosition={{ disabled: true }}`.
- Query sem ramo de erro (tela em branco) e lista sem `ListEmptyComponent`.
- Submit sem `disabled` durante o envio.
- `ScrollView` comum com campo de texto e sem `KeyboardAwareScrollView`/`automaticallyAdjustKeyboardInsets` (o teclado cobre o campo de baixo).
- `TextInput editable={false}` com placeholder e sem `value` (campo falso) e `append({ value: "" })` num "+" (linha vazia em vez de adicionar o digitado).
