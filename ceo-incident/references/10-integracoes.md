# Integrações

A `ceo-incident` conduz o incidente. O resto ela chama, se a skill estiver instalada; sem ela, diga o que ficou de fora.

| Situação | Chamar |
|---|---|
| Pausar phased release, halt no Play, versão corrigida, OTA ou build (o texto de rollback é dela: `references/07-lancamento-gradual-e-rollback.md`) | `ceo-ship` |
| Explicar o incidente para o dono ou sócio em linguagem de negócio (o aviso ao cliente final é daqui: `assets/aviso-cliente-template.md`) | `ceo-brief` |
| Reproduzir o bug no app, provar a correção com vídeo | `ceo-mobile-qa` |
| Conferir se dados ficaram inconsistentes (SELECT só leitura) | `ceo-bug-bash` |
| Causa provável é dependência vulnerável ou SDK | `ceo-deps` |
| Revisar a correção antes de subir | `ceo-code-review` |
| Dado pessoal afetado (vazamento, acesso indevido, dado exposto em log) | `ceo-privacy` (comunicação à ANPD em 3 dias úteis; confira em requisitos da `ceo-privacy`, `data/requisitos.csv` IN01) |

Bug sem urgência (um cliente, sem impacto amplo) não é incidente: `ceo-mobile-qa`.
