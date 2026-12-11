# Postmortem sem culpa

Consultado em 2026-10-19. Modelo: `assets/postmortem-template.md`.

## Quando

- Gatilhos do Google: impacto visível acima de um limite, qualquer perda de dados, intervenção manual (rollback, desvio de tráfego), resolução demorada, falha de monitoramento [fonte: https://sre.google/sre-book/postmortem-culture/].
- PagerDuty: obrigatório em SEV1 e SEV2, reunião em até 3 dias corridos (SEV1) ou 5 dias úteis (SEV2) [fonte: https://response.pagerduty.com/after/post_mortem_process/]. Atlassian: SEV1 e SEV2, opcional nos demais [fonte: https://www.atlassian.com/incident-management/handbook/postmortems].

## Como

- Sem culpa: causas que contribuíram, sem acusar pessoa ou time [fonte: https://sre.google/sre-book/postmortem-culture/]. Fatos, sem julgamento pessoal; "o quê", não "quem" [fonte: https://sre.google/workbook/postmortem-culture/].
- Seções de referência da Atlassian: resumo, antecedentes, falha, impacto, detecção, resposta, recuperação, linha do tempo, cinco porquês, causa raiz, lições, ações corretivas [fonte: https://www.atlassian.com/incident-management/handbook/postmortems]. O modelo desta skill é a versão curta disso.
- Toda ação tem dono e um jeito de acompanhar; ações melhoram o sistema, não as pessoas [fonte: https://sre.google/workbook/postmortem-culture/]. A Atlassian dá 4 ou 8 semanas para ações prioritárias [fonte: https://www.atlassian.com/incident-management/handbook/postmortems].
- Publique enquanto está fresco: o bom exemplo do Workbook circulou em menos de 1 semana, o ruim 4 meses depois (exemplo, não regra) [fonte: https://sre.google/workbook/postmortem-culture/].

## Ações típicas de app + servidor

Antes das ações, classifique o que contribuiu pelas causas comuns de falha: ponto único de falha (uma instância, um banco, um certificado, um cliente OAuth), vazamento de recurso (conexão que nunca volta ao pool, chamada sem timeout), carga inesperada (lote, rajada de retentativas que se multiplicam em vários níveis) e falha em cascata (dependência lenta, fila acumula, banco segura conexões, tudo para). Priorize as ações por probabilidade × impacto [fonte: Vitillo, *Understanding Distributed Systems*, cap. "Common failure causes"].

Só proponha as que se ligam às causas do incidente:
- Detectar antes: alerta na taxa crash-free ou de erro (`data/sinais.csv`); monitor externo no `/health` (HC01). Alerte no sintoma que o usuário sente (taxa de sucesso de um fluxo, fila parada), medido como razão eventos bons ÷ total (SLI) com meta (SLO), não em cada pico de memória [fonte: https://sre.google/workbook/alerting-on-slos/].
- Isolar a dependência: timeout em toda chamada de rede, retentativa com backoff e jitter em um nível só, disjuntor e `/health` que não cai quando um terceiro cai (`ceo-code-review`, `references/distributed-systems.md`).
- Servidor de pé: backup, healthcheck, limite do pre-deploy, drenagem e alvos de rollback anotados (`references/11-contingencia-servidor.md`).
- Mitigar mais rápido: rollback ensaiado, lançamento gradual (phased release, staged rollout, `--rollout-percentage` no EAS Update), kill switch.
- Prevenir: teste do fluxo que quebrou (`ceo-mobile-qa`), migração compatível com a versão anterior, atualização de dependência vulnerável (`ceo-deps`).

## Para o cliente

Se houve aviso, feche com 2 a 3 frases: o que aconteceu, desculpa sincera, o que muda [fonte: https://response.pagerduty.com/after/post_mortem_template/].
