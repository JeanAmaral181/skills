# Invariantes de dados

Bug de regra de negócio muitas vezes não aparece na tela de quem testa: aparece no banco, semanas depois, em poucos registros. Invariante é uma regra que tem que valer para toda linha ("uma assinatura ativa por cliente"). Cada uma vira um `SELECT` que lista quem viola. Resultado vazio é saúde; resultado com linhas é suspeita para investigar, não sentença.

## De onde tirar as regras

Leia o código que decide, não o que mostra: funções de saldo, jobs agendados, mudanças de status, validações. Cada regra que o código assume e o banco não garante (sem constraint, sem índice único) é candidata.

| Padrão | Pergunta em SQL | Por que quebra |
|---|---|---|
| Campo guardado x valor derivado | o contador salvo (saldo, total, restante) bate com o que a regra calcula a partir das linhas? | o contador é atualizado num caminho e esquecido em outro |
| Um ativo por dono | existe dono com mais de um registro ativo? | falta índice único parcial; duas requisições ao mesmo tempo |
| Status x data | registro "concluído" sem data de conclusão, "em andamento" há horas, "pendente" já vencido | não existe job que fecha ou vence; o job só olha uma coluna |
| Lote misturado | o agrupamento atual (ciclo, período, fatura) junta itens de antes e depois do início do contrato vigente? | renovação reaproveita o lote em vez de abrir outro |
| Data de fim | fim salvo diverge do fim do contrato vigente; fim no passado com itens ainda abertos | só um caminho recalcula a data |
| Job x estado | lembrete agendado para item cancelado; item futuro sem lembrete; job em erro repetido | cancelamento não cancela o job; agendamento falhou calado |
| Ids de espaços diferentes | a mesma coluna guarda às vezes id de usuário, às vezes id de conexão | registro antigo some da tela de quem deveria ver |
| Dia local | data guardada em UTC comparada com "hoje" no fuso do usuário | item da noite cai no dia errado |
| Horário estranho | horário de madrugada, ou minuto igual ao minuto de criação do registro | campo de data que grava a hora do relógio quando só a data foi escolhida |
| Conexão entre papéis | pedido pendente velho, aceito sem conexão criada, conexão duplicada | aceite e conexão em passos separados, sem transação ou sem índice único |
| Tipo sem destino | notificação com tipo que o app não trata | servidor ganhou tipo novo e o app não |

## Como escrever

- Um arquivo por grupo de regra; cada checagem com id (`I1.1`), uma frase do que viola e o `SELECT`.
- Saída curta: `I1.1 descrição: N` e no máximo 4 linhas de exemplo. Ids como texto, nada de dado pessoal além do necessário para achar o registro.
- No topo do grupo, a regra do código em uma ou duas linhas, com o arquivo e a função de onde ela veio. É isso que permite decidir se N > 0 é bug ou regra mal entendida.
- Visão geral opcional por grupo (contagem por status, por lote) ajuda a ver o tamanho antes de abrir exemplos.

## Onde rodar

1. **Primeiro no banco local**, com o seed da sessão. Toda checagem tem que rodar sem erro e voltar vazia nos dados que a sessão criou corretamente.
2. **Produção só com autorização explícita do dono, e só leitura.** Abra a transação como somente leitura (`SET TRANSACTION READ ONLY` ou `default_transaction_read_only`) ou use um usuário de banco só com SELECT. Nada de `UPDATE` "para corrigir já": correção de dado vira migração revisada.
3. Credenciais, ids de serviço, chaves SSH e o próprio script com SQL do app ficam no repo do app (`.ceo/bug-bash/invariants/`, fora do git) ou no CI dele. Nunca na pasta da skill.

## Auditoria de produção só leitura

Só com autorização explícita do dono, nesta rodada.

- Toda consulta dentro de `BEGIN; SET TRANSACTION READ ONLY; ...; ROLLBACK;` (ou a transação do ORM com `SET TRANSACTION READ ONLY` como primeiro comando), pelo console remoto da release. Use um script que recusa `INSERT`, `UPDATE`, `DELETE`, `ALTER`, `DROP` e `TRUNCATE` antes de mandar.
- Relatório sem e-mail, telefone ou token: id curto (8 caracteres) e primeiro nome.
- Roteiro que rende, nesta ordem:
  1. Erros dos logs por status (5xx; 4xx agrupados). 404 de varredura atrás de `.env` é ruído. Logs de borda podem cobrir só o deploy atual: diga o que ficou de fora.
  2. Jobs em erro: descartados e em nova tentativa, agrupados por worker. Job de entidade já apagada (conta excluída) é órfão.
  3. Contas: por papel, sem papel ou sem perfil, e-mail não confirmado, mesmo nome em contas diferentes, token de push órfão ou repetido em duas contas.
  4. Conexões entre papéis: pedido pendente velho, aceito sem conexão criada, conexão duplicada.
  5. Invariantes da tabela acima: saldo salvo x calculado, status x data (agendado no passado), horário estranho, contrato com datas invertidas, notificação com tipo sem destino.
- Achado de dado vira bug de código quando o padrão aponta a causa (horário igual ao minuto da criação → seletor de data). Procure a causa no código antes de reportar como "dado ruim": o bug segue gerando registro errado até a correção.
- Regra de produto que o dado revela (registro no passado que nunca fecha, pedido com dois vendedores quando a tela mostra um) vai para "decisões que são suas" (`04-relatorio.md`), não para bug.

## Do achado à correção

N > 0: abra 1 exemplo inteiro, reproduza o caminho que o gerou no ambiente local, escreva o teste que falha e corrija o caminho. A checagem continua no conjunto e roda de novo depois do deploy; o número tem que cair para 0 nos registros novos. Registros antigos viram migração de dados separada, com o dono decidindo.

## Fontes

- PostgreSQL, SET TRANSACTION (modo READ ONLY): https://www.postgresql.org/docs/current/sql-set-transaction.html
- PostgreSQL, default_transaction_read_only: https://www.postgresql.org/docs/current/runtime-config-client.html
