# Integrações

A `ceo-brief` resume e traduz. O resto ela chama, sempre se a skill estiver instalada; sem ela, diga o que ficou de fora do brief.

| Situação | Chamar |
|---|---|
| App mobile: o que já está na loja, o que precisa de versão nova, se dá para mandar por atualização pelo ar | `ceo-ship` |
| Bug relatado por cliente: confirmar se acontece e em que versão | `ceo-mobile-qa` |
| Risco em dependência, vulnerabilidade, SDK ou loja exigindo versão mínima | `ceo-deps` |
| "Esse PR está bom?", qualidade do código, não só o que ele faz | `ceo-code-review` |
| Lista do que o cliente vai achar feio antes de lançar | `ceo-bug-bash` |
| Incidente em andamento, ou aviso de incidente para o cliente final | `ceo-incident` (modelo `assets/aviso-cliente-template.md`) |
| Melhoria que é de UX ou de código ("o que melhorar no app") | `ceo-ux` ou `ceo-code-review`; aqui só a revisão semanal para o dono |
| Abrir PR, postar o brief em algum lugar | não é desta skill; só com pedido explícito do dono |

A `ceo-brief` não testa, não corrige e não envia: ela mostra e aponta.
