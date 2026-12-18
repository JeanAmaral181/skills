# Heurísticas e rubrica

A rubrica existe para que duas análises do mesmo app cheguem ao mesmo resultado. Sem ela, a nota depende do humor do modelo.

## Nielsen, de 0 a 4

Pontue cada uma das 10 heurísticas (H01 a H10 em `data/heuristics.csv`):

| Nota | Significado |
|---|---|
| 4 | Sem problema observado |
| 3 | Problema cosmético, não atrapalha a tarefa |
| 2 | Atrito: a tarefa sai, mas custa |
| 1 | Erro frequente ou perda de dado |
| 0 | Bloqueia a tarefa |
| n/a | Não se aplica ou não foi observável |

A nota final é a média das heurísticas pontuadas. `n/a` sai do denominador. Escreva quantas foram `n/a`: uma nota 3,8 com 6 `n/a` diz pouco.

A nota não é o produto. O CEO quer os achados. Use a nota numa linha do veredito e siga em frente.

## Severidade do achado

| Nível | Critério | Exemplo |
|---|---|---|
| **P0** | Impede concluir a tarefa principal ou perde dado | Dado digitado se perde ao sair da tela (ex.: carrinho, transferência) |
| **P1** | Erro frequente, confusão que gera suporte, acessibilidade que exclui | Botão de 32pt, contraste 2,8:1 [medido] |
| **P2** | Atrito que o usuário contorna | Tarefa frequente com 5 toques |
| **P3** | Polimento | Espaçamento inconsistente entre cards |

Na dúvida entre dois níveis, escolha o menor e diga por quê. Inflar severidade para parecer relevante é um dos vícios da análise feita por IA.

## Laws of UX que mais aparecem em mobile

- **Doherty (H11)**: resposta abaixo de 400ms mantém o ritmo. Acima disso, dê feedback.
- **Fitts (H12)**: o CTA principal fica grande e na zona do polegar (metade de baixo da tela).
- **Hick (H13)**: muitas opções de mesmo peso atrasam a decisão. Hierarquize.

## As outras leis que valem a pena (H28 a H42)

Use como lente de diagnóstico, nunca como enfeite: cada achado cita a lei **e** o que se vê na tela, com arquivo:linha ou print. Lei sem evidência é opinião.

| Lei | O que olhar na tela | Correção típica |
|---|---|---|
| **Jakob (H28)** | Padrão próprio onde o usuário espera o da plataforma: voltar, abas, busca, puxar para atualizar | Use o padrão nativo; inove só onde o app se diferencia |
| **Miller (H29)** | Código, telefone, CPF, PIX ou lista longa num bloco só | Fragmente em grupos (`123.456.789-00`, seções). Não use "7±2" como limite de itens de menu: a própria Laws of UX alerta contra isso |
| **Tesler (H30)** | O usuário faz o trabalho que o app poderia fazer: digitar CEP e endereço, escolher fuso, formatar valor | Toda complexidade tem um dono; puxe para o sistema (autocompletar, padrão inteligente, máscara) |
| **Postel (H31)** | Campo que recusa CPF com ponto, telefone com espaço, e-mail com espaço no fim | Aceite o que é razoável na entrada, normalize por dentro, mostre no formato certo |
| **Von Restorff (H32)** | Dois destaques competindo; destaque só por cor | Um destaque por tela; reforce com forma ou texto, não só cor (daltonismo) |
| **Estética-usabilidade (H33)** | Usuário de teste elogia o visual e não percebe que errou o caminho | Meça a tarefa (concluiu? quantos toques?), não a opinião |
| **Pico-fim (H34)** | O fim do fluxo principal (pagamento, envio, cadastro) e o pior momento (erro) | Capriche na confirmação final e no erro com saída; o resto pesa menos na lembrança |
| **Posição serial (H35)** | Ação principal enterrada no meio de lista ou barra de abas | Mais importante no início e no fim; o meio é o que se esquece |
| **Gradiente de meta (H36)** | Fluxo longo sem progresso visível | Barra ou "passo 2 de 3"; comece o progresso já andado quando for verdade (ex.: conta criada conta como passo) |
| **Pareto (H37)** | Tela que dá o mesmo peso à tarefa de 80% do uso e à de 5% | Mapeie as tarefas mais frequentes (analytics ou conversa) e dê a elas o lugar e o tamanho |
| **Occam (H38)** | Elemento, passo ou campo que não muda nenhuma decisão | Tire. Entre duas soluções que resolvem, fique com a mais simples |
| **Proximidade e região comum (H39)** | Espaço igual entre itens de grupos diferentes; rótulo mais perto do campo errado | Espaço menor dentro do grupo que entre grupos; card ou fundo para agrupar |
| **Semelhança (H40)** | Link com cara de texto, chip com cara de botão, dois estilos para a mesma ação | O que funciona igual parece igual; o que é diferente parece diferente |
| **Continuidade e fechamento (H41)** | Carrossel que termina rente à borda (ninguém sabe que rola); alinhamento que quebra no meio | Deixe o próximo item cortado na borda; mantenha o eixo de alinhamento |
| **Weber (H42)** | Hierarquia com tamanhos quase iguais (15 e 16 pt); redesenho que muda tudo de uma vez | Diferença de hierarquia tem que ser percebida (salto claro de tamanho ou peso); em app maduro, mude em passos que o usuário acompanha |

Fontes (consultado em 2026-12): https://lawsofux.com/ (uma página por lei, links em `data/heuristics.csv`), https://www.nngroup.com/articles/gestalt-proximity/, https://www.nngroup.com/articles/gestalt-similarity/, https://www.nngroup.com/articles/common-region/, https://www.interaction-design.org/literature/topics/gestalt-principles, https://en.wikipedia.org/wiki/Just-noticeable_difference (Weber é psicofísica, não está na Laws of UX).

## Onde a IA erra (revise você mesmo)

No estudo com GPT-4o contra especialistas (arXiv 2506.16345), o modelo foi bem em "estética e minimalismo" e em "correspondência com o mundo real", e mal em:

- **H07 Flexibilidade e eficiência**: exige percorrer a tarefa repetida vezes. Conte os toques da tarefa mais frequente.
- **H03 Controle e liberdade**: exige testar desfazer, voltar e cancelar de verdade.

Para essas duas, não pontue a partir de um print. Percorra o fluxo (app rodando) ou siga o código da ação até o fim.

## Consulta

```bash
python <skill>/scripts/search.py "voltar android sheet" --domain heuristics
```

Cada linha traz a detecção, a severidade padrão e a fonte. A severidade padrão é ponto de partida: o contexto do app pode subir ou descer.
