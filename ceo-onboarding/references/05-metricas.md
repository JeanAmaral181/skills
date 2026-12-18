# Métricas

Métrica de sucesso é a ação de ativação acontecer mais cedo e mais vezes, não "viu a dica". Chameleon e Produktly medem conclusão de tour; isso é meio, não fim.

## Definições (consultado em 2026-12)

- **Taxa de ativação** = usuários novos que fizeram a ação-chave ÷ usuários novos no período × 100. https://mixpanel.com/blog/product-led-growth/ ; Amplitude usa a mesma conta com o "aha moment". https://amplitude.com/en-us/blog/freemium-free-trial-metrics
- **Time to value (TTV)** = tempo do cadastro até a pessoa receber o benefício. Amplitude separa de *time to activation* (completar a ação vs receber o resultado): num app de pedidos de uma loja, publicar o produto é ativação; receber o 1º pedido é valor. https://amplitude.com/blog/time-to-value-drives-user-retention
- **Benchmarks de ativação:** Userpilot 2024 (547 empresas SaaS): ativação 41,6% em sales-led contra 34,6% em product-led; TTV de cerca de 1 dia e meio nos dois. É SaaS web, só ordem de grandeza. https://userpilot.com/blog/product-metrics-benchmark-report/ . Números de ativação D7 do Amplitude não trazem amostra na página: não use.
- **Permissão como funil:** para cada permissão, `permission_prompted` → `permission_result` com `granted`, por papel e por gatilho (`launch`/`context`). Concessão baixa com gatilho automático é sinal de pedido fora de hora (`08-permissoes.md`).

## Eventos

| Evento | Propriedades |
|---|---|
| `tip_shown` | `tip_id`, `role`, `trigger` (`auto`/`user`), `app_version` |
| `tip_dismissed` | `tip_id`, `role`, `how` (`button`/`outside`/`back`/`skip_all`) |
| `tip_target_tapped` | `tip_id`, `role` |
| `tips_reset` | `role` |
| `checklist_item_done` | `item_id`, `role`, `hours_since_signup` |
| `checklist_dismissed` | `role`, `items_done` |
| `checklist_completed` | `role`, `hours_since_signup` |
| `permission_prompted` / `permission_result` | `permission`, `trigger` (`launch`/`context`), `result` (`granted`/`denied`/`blocked`) |
| `activation` | `role`, `hours_since_signup` (disparado pelo servidor quando o dado de ativação nasce, se a ferramenta aceita evento de servidor) |

Use o client de analytics que o app já tem. Sem analytics, as mesmas perguntas saem do banco (datas de criação dos dados vs data de cadastro).

## Perguntas para o painel

1. % de usuários novos ativados em 24 h e em 7 dias, antes e depois do lançamento, por papel.
2. Tempo mediano do cadastro até a ativação.
3. Por dica: `tip_target_tapped / tip_shown` (a dica levou à ação?) e `tip_dismissed how=skip_all` (irritou?).
4. Checklist: qual item trava (maior queda entre item N e N+1).
5. Retenção D1 e D7 de quem ativou vs quem não ativou (correlação, não causa).

## Comparação justa

- Antes/depois só vale com a mesma origem de usuários e sem outra mudança grande no período. Diga isso no relatório.
- Se der, feature flag com metade dos novos sem as dicas por 2 a 4 semanas [estimado]. Amostra pequena (poucas dezenas de cadastros por semana) não dá significância: reporte como tendência.
- Referência de mercado para D1/D7 é fonte secundária (https://www.plotline.so/blog/retention-rates-mobile-apps-by-industry). Use só como ordem de grandeza.
