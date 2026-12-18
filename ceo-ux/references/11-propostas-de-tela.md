# Propostas de tela

Uma proposta boa tem uma hipótese. Três variações de cor não são três propostas: são uma proposta indecisa.

## Quantas e quais

**2 ou 3 alternativas, cada uma apostando numa hipótese diferente.** Ex.: para a tela "extrato" de um app de finanças:

- **A. Foco no saldo:** saldo disponível e próxima conta a pagar em destaque, só os últimos lançamentos abaixo. Aposta: o usuário abre para saber se pode gastar.
- **B. Lista completa:** todos os lançamentos agrupados por dia, com busca e filtro por categoria fixos no topo. Aposta: o usuário quer conferir e achar um lançamento específico rápido.
- **C. Híbrido:** resumo do mês recolhível no topo e a lista agrupada abaixo.

Recomende uma, com o porquê em uma frase ligada a evidência (benchmark, review, heurística).

## O que cada alternativa tem que ter

Use `assets/screen-proposal-template.md`:

1. **Hipótese** em uma frase.
2. **Estrutura:** wireframe ou mockup, com a hierarquia de cima para baixo.
3. **Componentes do DS** usados. Estenda o do DS; crie só o que o DS não tem, documentado como pedido ao DS (nada de componente paralelo).
4. **Estados:** default, loading, vazio, erro, offline e sucesso. Todos aparecem na proposta, com uma linha cada dizendo o que o usuário vê. Desenhe pelo menos loading, vazio e erro. Proposta sem vazio e offline volta para a mesa.
5. **iOS:** onde entra o Liquid Glass (só navegação e controles flutuantes).
6. **Android:** quais elementos do Material 3 Expressive (motion por spring, button group, loading indicator).
7. **Funções:** o que a tela faz de novo. Exemplos: Live Activity, optimistic UI, desfazer.
8. **Risco:** o que pode dar errado ou o que custa caro implementar.

## Onde desenhar

| Situação | Onde |
|---|---|
| O CEO usa Pencil ou o repo tem `.pen` | Pencil MCP: uma linha de telas por alternativa, com o fluxo de toque (`14-fluxo-no-pencil.md`) |
| Exploração visual rápida, fora de repo | artifact do tipo Design |
| Proposta já aprovada, para implementar | código no repo, medido contra a referência |
| Projeto com DS na config | componentes do DS (`design.ds_skill`) |
| Tema do repo definido (ex.: dark-only) | respeite o tema, não proponha modo claro |

## Qualidade antes de mostrar

- Passe a proposta pela lista de `07-anti-slop-visual.md`. Troque o logo mentalmente: se servir para qualquer app, está genérica.
- Use dado realista: nome longo (ex.: produto com 60 caracteres), 0 itens, 50 itens, texto em pt-BR.
- Toque mínimo: 44pt no iOS e 48dp no Android. CTA principal na metade de baixo.
- Contraste de todo texto sobre fundo novo medido com `contrast.py`.

## Checklist da proposta (lista única)

Marque só os temas que a tela toca. Cada tema tem o detalhe no arquivo citado.

### Navegação e estados (`visual/arquitetura-de-ux.md`)

- [ ] Inventário: os substantivos e verbos da feature, e onde cada um mora (aba, stack, sheet, modal).
- [ ] Nenhuma aba é ação. Nenhuma aba da tab bar some conforme o estado (aba dentro da página: H25). São de 3 a 5 abas.
- [ ] Profundidade de 2 níveis ou menos a partir da aba para as tarefas frequentes.
- [ ] Uma sheet por vez. Fluxo de várias etapas não está em sheet.
- [ ] Tabela de estados preenchida por região: primeira carga, recarga, os dois vazios, erro, parcial, offline e permissão.
- [ ] Deep link e push abrem o detalhe com caminho de volta coerente (testar no app rodando).
- [ ] Mapa de rotas (`app/`) anexado à proposta quando ela muda a navegação.

### Tokens e tema (`visual/tokens-e-temas.md`)

- [ ] Nenhum hex, número de espaçamento ou duração solto na tela: só tokens semânticos ou de componente.
- [ ] Todo token novo pedido pela tela vem listado com o valor nos 2 temas (e no contraste, se houver).
- [ ] O token de componente só existe quando há variação real.
- [ ] A troca de tema não re-renderiza a árvore inteira (Unistyles), ou o custo é aceito e declarado (Context).
- [ ] Paridade: os mesmos papéis semânticos no iOS e no Android. Os valores podem diferir (M3 no Android).
- [ ] A lib escolhida roda no fluxo do time (Expo Go ou dev build) e no SDK do projeto.

### Modo escuro (`visual/modo-escuro.md`)

- [ ] Toda cor da tela vem de token semântico. Nenhum hex no componente.
- [ ] Os níveis de superfície estão declarados (base, card, sheet, popover) e sobem de tom no escuro.
- [ ] A cor de marca no escuro tem valor próprio e contraste medido sobre a superfície onde aparece.
- [ ] Imagens e ilustrações: a lista de assets com variante escura, ou o tratamento (escurecer, contorno).
- [ ] Status bar em `auto`. Sem flash branco na abertura: a cor de fundo raiz bate com o tema.
- [ ] Prints de claro e escuro, e escuro com alto contraste.
- [ ] A preferência do usuário, se existir, tem 3 opções (sistema, claro, escuro) e fica em Ajustes.

### Liquid Glass (`visual/liquid-glass.md`)

- [ ] Cada vidro nomeado e na camada de navegação ou controle. Nenhum em item de lista.
- [ ] No máximo 2 vidros custom na tela e nenhum vidro sobre vidro.
- [ ] `regular` ou `clear` justificado. `clear` só sobre mídia, com camada escura se a mídia for clara.
- [ ] Contraste de texto e ícone medido contra o pior fundo que passa por baixo, e o estado de repouso (topo da tela) legível sem depender do scroll (`scripts/contrast.py`).
- [ ] Cor só na ação primária. Ícones e rótulos da tab com `DynamicColorIOS` ou `PlatformColor`.
- [ ] Testado com Reduce Transparency, Increase Contrast, Reduce Motion, claro e escuro, e o slider do iOS 27 nos dois extremos.
- [ ] Fallback declarado para iOS < 26 e para Android (M3: superfície tonal, `visual/vidro-e-blur.md`).
- [ ] Alvos de 44 pt ou mais. Controles não somem nem trocam de lugar conforme o contexto (crítica da NN/g ao iOS 26).
- [ ] Nenhuma `opacity` < 1 no `GlassView` nem nos pais.

### Vidro e blur (`visual/vidro-e-blur.md`)

- [ ] Cada camada translúcida tem função nomeada (separar controle de mídia, manter contexto). Nenhuma é decorativa.
- [ ] Contraste calculado com a fórmula de mistura nos dois extremos do fundo. Texto 4,5:1, ícone 3:1.
- [ ] Texto secundário fora do vidro, ou com label do sistema.
- [ ] Coluna Android preenchida: API 31+, ≤ 30, aparelho fraco, economia de bateria.
- [ ] No Android, nenhum blur em lista, sobre mapa ou sobre vídeo em `SurfaceView`.
- [ ] Reduce Transparency (iOS) troca para sólido e a tela continua hierárquica.
- [ ] Custo declarado: quantos `BlurView`, raio e intensidade, quantos `BlurTargetView`.

### Motion (`visual/sistema-de-motion.md`)

- [ ] Toda animação usa um token de `motion.ts`, com duração e curva declaradas. Nenhum número solto.
- [ ] Protagonista, ordem e stagger declarados. Navegação = sistema.
- [ ] Interrupção descrita: o que acontece se o usuário tocar no meio.
- [ ] Reduce Motion por animação: "vira fade", "some" ou "estático". Loops CSS tratados à mão.
- [ ] Haptic por evento (tabela de `sistema-de-motion.md`), nunca em scroll.
- [ ] Versões: SET só com Reanimated 4.8 em dev build; RNGH 3 só no SDK 58+.
- [ ] Cada animação tem gatilho nomeado (seleção, chegada de dado, erro, conclusão).
- [ ] Um loop decorativo por tela, com ciclo e pausa fora de foco; só transform/opacity em loops e gestos.
- [ ] Paridade: o que o Android faz quando o iOS usa SF Symbols ou Liquid Glass (`05-plataformas.md`).
- [ ] Custo no Android médio: orçamento de componentes animados (`17-performance-cross-platform.md`).

### Acabamento (`visual/detalhes-de-acabamento.md`)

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

## Depois da escolha

A alternativa aprovada vira a referência. A partir daí vale `09-estabilidade-de-tela.md`: ajustes posteriores não redesenham.
