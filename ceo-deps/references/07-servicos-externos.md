# Serviços externos

Num SaaS, parte das dependências não é pacote: é serviço (pagamento, e-mail, auth, push, storage, SMS). Se ele cai e o app não está preparado, o app cai junto.

## Inventário

Ache os serviços pelo código e pela config, não pela memória:
- Elixir: `config/runtime.exs` (chaves e URLs), módulos que usam `Req`, `Swoosh`, `ExAws`, `Assent`.
- Mobile: `app.config.ts` (plugins de Firebase, Sentry...), `src/api/`, variáveis `EXPO_PUBLIC_*`.

Para cada um: o que faz, onde é chamado, o que acontece se cair.

## O que checar em cada chamada

Timeout, retry, circuit breaker, trabalho fora do request e fallback são revisão de código: o dono é `ceo-code-review` (`references/distributed-systems.md`, seções "Timeouts and retries" e "Protecting yourself and others"). Em 2 linhas: toda chamada tem timeout explícito (o padrão da lib é longo: Req 15 s de receive, fetch do Node 300 s) e retry só em erro transitório de operação idempotente, com backoff e jitter, numa camada só. Aqui a deps só registra o serviço e o risco de troca: cliente do serviço isolado num módulo só, não SDK chamado de qualquer lugar.

Req: o padrão `retry: :safe_transient` só repete GET/HEAD; `:transient` repete POST também, então precisa de idempotência. Swoosh: o cliente padrão é o Hackney (por isso a dependência existe); `Swoosh.ApiClient.Req` e Finch são alternativas.

## SLA

Regra do "nove extra" (ACM Queue): cada dependência crítica precisa de um nove a mais de disponibilidade que o serviço que depende dela. Sem isso, mitigue com fila, cache ou degradação. Não invente o SLA de um fornecedor: cite a página dele ou escreva "SLA não verificado".

## Lock-in

Pergunte só quando importa: o que custaria trocar o provedor? Se o SDK está espalhado (`references/06-arquitetura-e-acoplamento.md`), o custo é alto, e isso entra no relatório como risco, não como tarefa.
