# 03. Ataques funcionais

Fontes em `_pesquisa.md` §1.5 e §2.

## Dado
- 0, 1, muitos; primeiro, meio, último; Goldilocks (grande demais, pequeno demais, normal).
- Texto: 200 caracteres, acentos, emoji, só espaços, espaço no fim, colar com quebra de linha.
- Número: 0, negativo, vírgula e ponto, colar "R$ 1.234,50", limite máximo.
- Máscaras BR: telefone com e sem 9, CPF, moeda; apagar do meio; autofill.
- Unicidade: mesmo e-mail, mesma entidade com caixa trocada, mesmo agendamento no mesmo horário.
- Ciclo de vida: criar → ver em outra tela → editar → apagar → conferir que sumiu de todo lugar.

## Tempo
- Agendamento de hoje que já passou, que começa em 5 min, às 23:30 (vira outro dia em UTC), na virada do mês.
- App aberto na virada da meia-noite. Aparelho em outro fuso (Manaus).
- Coisa que expira: código, convite, vínculo ou assinatura no último dia, sessão (token).
- Campo de data e hora: escolha só a data e salve. Valor inicial `""` com `value ?? new Date()` abre o seletor em data inválida e grava a hora do relógio (`""` não é nullish). Esperado: horário padrão igual ao do outro fluxo de criação. Regra `date-fallback-nullish`.

## Ciclo de vida e interrupção
- Background no meio do envio e volta; matar o app no meio do fluxo e reabrir.
- Central de notificações puxada com formulário aberto (estado `inactive`).
- Logout e login de outra conta/papel no mesmo aparelho: nada pode vazar (lista, cache, notificação na Central, toque que abre conteúdo da conta anterior). Um token de push por aparelho e conta logada: quem alterna contas só recebe a da conta logada, e isso não é bug.

## Rede
- Offline na abertura; cair no meio do envio; voltar. Erro tem mensagem humana e botão de tentar de novo.
- Retry de POST: conte no banco se nasceram dois.

## Duplo toque
Dois toques rápidos em todo botão que cria ou cobra (salvar, agendar, aceitar, pagar, concluir). Confira no banco.

## Corrida de transição de status (servidor)
- Ações opostas no mesmo registro ao mesmo tempo (reativar x concluir, aceitar x recusar, aceitar duas vezes): 10 a 30 requisições paralelas (threads ou asyncio) e confira o estado final no banco, não só os códigos HTTP. Esperado: uma vence (200), as outras 409 ou noop, e nada regride (concluído que volta a agendado com data de conclusão preenchida).
- Causa típica: a decisão usa a struct lida no começo da requisição. Correção: dentro da transação, reler a linha com `FOR UPDATE` e decidir de novo pelo estado fresco, na ordem de locks que o contexto já usa.
- Teste determinístico sem threads: guarde a struct, mude a linha no banco direto (`update_all`), chame a função com a struct velha e confira que o banco não regrediu. Veja falhar sem a correção.
- Também: dois pedidos do mesmo par ao mesmo tempo (índice único parcial ou lock por chave), consumir saldo em paralelo (nunca negativo), registro de atividade duplicado em confirmações simultâneas.

## Notificações
- Para cada tipo que o servidor cria (grep da função que notifica), o app precisa de: atualizar a tela com push recebida com o app aberto, com evento de socket e no toque, e de rota de toque. Tipo novo sem tratador deixa a tela velha até puxar para atualizar, mesmo com o sino subindo.
- O toque na lista de notificações dentro do app usa a mesma função de destino da push; tipo sem tela própria só marca como lida.

## Navegação
- Voltar leva para onde o usuário espera (de onde veio, não para a raiz).
- Deep link frio e quente, sem login e com o papel errado.
- Aba trocada no meio de um formulário: perdeu o que digitou?

## Permissões
Negar e revogar depois (contatos, câmera, notificações, localização): o app continua útil e explica.

## Multiusuário
Papel A muda, papel B vê (e vice-versa) sem matar o app. Sheet ou modal de resposta aberto enquanto o outro lado responde em outro aparelho: o usuário preenche tudo e só no fim vê "já respondido" (esperado: fechar ou avisar ao receber o evento). Dois atores no mesmo dado ao mesmo tempo. Ator B por API: se a skill `ceo-mobile-qa` estiver instalada, use o ator dela (`phx_actor.mjs`); senão, curl com o token do ator B (login por API, `Authorization: Bearer <token>`) e confira a mudança no app aberto.

## API (sem simulador)
- BINMEN: Boundary, Invalid, Null, Method, Empty, Negative em cada campo.
- VADER: Verbs, Auth (token de outro usuário, outro papel, sem token), Data, Errors (500 é bug sempre), Responsiveness.
- Tente ler e alterar recurso de outro usuário (mesmo papel e papel diferente) pelo id: 404/403, nunca 200. 401 também é bug (o app acha que a sessão expirou).
- Contrato: rode os schemas do app (zod/io-ts) contra a resposta real de cada GET que o app usa. Falha de parse vira tela "não encontrado" ou vazia.
- 500 é sempre bug: tamanho > coluna, `null` explícito, tipo errado, número que estoura a coluna.

## Pentest e estresse (só local)
Roteiro completo de segurança, com comandos e IDs OWASP: `08-pentest-local.md`. Aqui ficam só os lembretes de rodada de retorno e estresse.
- Nunca em produção; contas de teste só no banco local.
- Rodada de retorno: copie os scripts do pentest anterior, troque a URL base e rode de novo. Relate o que foi corrigido, o que ainda vale e o que continua seguro; depois ataque só as superfícies novas.
- Rate limiter que libera 127.0.0.1: teste com `X-Forwarded-For` no formato do proxy de produção.
- Estresse por endpoint com `ab -k -c {20,50,100} -t 30`: p50/p95, req/s, erros, pico de memória do servidor, espera na fila do pool do banco (log). Pare se a memória livre da máquina cair abaixo de 20%. Login lento é esperado (custo do hash); o resto não.
