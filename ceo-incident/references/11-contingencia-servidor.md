# Contingência do servidor em PaaS

Consultado em 2026-11-14. Para servidor com uma réplica em PaaS (Railway, Render, Fly, Heroku). Comandos com fonte em `data/mitigacao.csv` (SV22 a SV30). Use no postmortem como lista de ações e, antes do primeiro incidente, como checagem de prontidão.

## Riscos típicos

| Risco | O que acontece | Prevenção | Fonte |
|---|---|---|---|
| Backup do Postgres desligado | volume perdido é perda total | backups diário e semanal; manual antes de migração arriscada | https://docs.railway.com/volumes/backups |
| Sem healthcheck | build quebrado entra no ar e o deploy derruba a API | `/health` leve e healthcheck path no painel; sem 2xx no prazo o tráfego fica no deploy anterior | https://docs.railway.com/deployments/healthchecks |
| Reinício `On Failure` com limite | depois de 10 tentativas o serviço fica parado até alguém agir | política e limite conscientes; monitor externo avisa | https://docs.railway.com/deployments/restart-policy |
| Migração no pre-deploy sem limite de tempo | lock no banco prende o deploy sem fim | Pre-deploy Timeout; migração curta e compatível com o código anterior | https://docs.railway.com/deployments/pre-deploy-command |
| Deploy sem drenagem | requisição longa cai no meio da troca | alguns segundos de draining | https://docs.railway.com/deployments/deployment-teardown |
| Push ou e-mail disparado em tarefa sem supervisão | some no deploy ou no reinício | fila com job (ex.: Oban) ou tarefa supervisionada | https://elixir.hexdocs.pm/Task.html |
| Pool do banco dividido com o worker de jobs | pico de jobs deixa a API esperando conexão | medir a espera na fila do pool; pool ou limite de jobs separado | campo: auditoria de app Expo + Phoenix, 2026-11 |
| Cliente S3 com muitas retentativas e espera longa | upload trava a requisição quando o storage engasga | menos tentativas e prazo curto no upload | campo: auditoria de app Expo + Phoenix, 2026-11 |
| `force_ssl` com `exclude` fora do lugar | a opção é ignorada em silêncio; ao trocar o `exclude`, refaça a lista padrão de hosts | conferir onde a opção é lida e testar a rota excluída | https://plug.hexdocs.pm/Plug.SSL.html |

## Plano de prontidão

1. `/health` leve: `SELECT 1` com prazo curto; 503 se o banco não responder. Nada de chamar terceiro nem fazer consulta pesada.
2. Healthcheck path no painel apontando para `/health`.
3. Pre-deploy Timeout no comando de migração.
4. Draining de alguns segundos.
5. Backups diário e semanal; manual antes de migração arriscada.
6. Monitor externo no `/health` com alerta no celular: o healthcheck da plataforma só roda no início do deploy [fonte: https://docs.railway.com/deployments/healthchecks].
7. Alvos de rollback anotados antes de subir: deploy anterior do servidor e grupo da OTA anterior, como evento `nota:` no arquivo do incidente ou no registro do lançamento. Na hora do aperto, ninguém procura id.

Cada item muda produção: proposta com o passo exato e "sim" do usuário (`02-mitigar-primeiro.md`).

## Runbook "caiu"

1. **Confirmar:** `curl -sS -o /dev/null -w "%{http_code} %{time_total}\n" <url>/health` e página de status da plataforma (`data/sinais.csv`, ST10 a ST13).
2. **Ler:** logs do app e do banco pela CLI ou painel (SV06, SV22). Sem id, a CLI do Railway lê só o último deploy com sucesso: anote o que ficou de fora.
3. **Voltar:** rollback para o último deploy bom (SV05), com o comando exato e o "sim" do usuário antes (`02-mitigar-primeiro.md`). Não desfaz migração: confira se o código antigo roda com o esquema atual (`02-mitigar-primeiro.md`).
4. **Webhook do git não disparou:** deploy manual de um worktree limpo no commit bom (SV23), também só com o "sim", nunca do checkout com mudança local. Acompanhe até um estado final (sucesso, falha ou crash).
5. **Dado perdido ou corrompido:** pare e chame o usuário. Restore só se ele pedir pelo nome (SV25): cria volume novo e perde o que foi gravado depois do backup.
6. **Confirmar pelo cliente:** `/health` 2xx, taxa de erro de volta, um fluxo real testado. Mensagem de sucesso do comando não basta.

## Auditoria do banco de produção

Consultas só em transação somente leitura (DB01), pelo console remoto da release (`03-mitigar-servidor.md`), com confirmação mesmo para leitura. Um script que recusa `INSERT`, `UPDATE` e `DELETE` antes de mandar a consulta evita engano. No relatório, id curto (8 caracteres) no lugar de e-mail, telefone ou token. Roteiro em `01-sinais-e-triagem.md`.
