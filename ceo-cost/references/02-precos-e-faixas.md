# Preços e faixas

Consultado em 2026-12-11.

## Os CSVs
- `data/pricing.csv`: uma linha por serviço, plano e métrica. `included` é a franquia do plano; `price_low` e `price_high` são o preço por `unit` (faixa quando muda por região, contexto, tamanho ou data anunciada). `base` é mensalidade (`unit=year` divide por 12; `unit=once` fica fora do total mensal). `credit` é crédito do plano que abate a métrica em `unit`.
- `data/fees.csv`: taxas de loja e de pagamento em percentual e valor fixo.
- `data/levers.csv`: alavancas de economia com quando vale, risco e fonte.
Toda linha tem `source` (página oficial) e `checked_on` (data em que foi lida).

## Reconferir antes de afirmar
1. Ache a linha (`scripts/estimate.py --list <serviço>`).
2. Reabra a `source` (WebFetch). Página que carrega por JavaScript: tente o texto bruto ou a doc de cobrança do fornecedor.
3. Confira o número. Mudou: use o novo, cite a data de hoje e diga ao dono que o CSV está desatualizado.
4. Linha com `checked_on` de mais de 30 dias: o `estimate.py` já avisa; nunca repita o número sem reabrir.
5. Manutenção da tabela: `python3 scripts/estimate.py --freshness` sai 1 e lista, por página, as linhas com mais de 60 dias (`--max-age N` muda o limite). Ao atualizar, troque valor e `checked_on` juntos; sem conseguir conferir, esvazie o valor e escreva o motivo na própria linha (o total sai PARCIAL, nunca zero). Preço por faixa de volume (EAS MAU, Sentry, PostHog) fica no valor da primeira faixa, que é o caso de app pequeno; a queda por volume vai na coluna `includes`.

## Montar o uso
| Métrica | De onde tirar |
|---|---|
| `mau` | analytics, painel do Supabase ou Firebase Auth, EAS Update (usuários que receberam update) |
| `builds` | histórico do EAS ou do CI no mês |
| `egress_gb`, `storage_gb` | painel do host ou do storage |
| `ci_minutes`, `ci_minutes_macos` | aba de uso do GitHub |
| `input_mtok`, `output_mtok`, `cache_read_mtok`, `cache_write_mtok` | console da API de IA, ou chamadas por usuário x tokens por chamada x MAU |
| `compute_month`, `db_month` | quantas máquinas e bancos ficam ligados o mês todo |
| `receita`, `transacoes` | relatório da loja ou do gateway |

Não sabe: faixa larga (ex.: `mau=500-5000`) e diga que é faixa por falta de dado.

## Ler o resultado
- Total por moeda. USD e BRL só somam com câmbio dado pelo dono, com data.
- Por usuário ativo: o baixo divide o custo baixo pelo MAU alto; o alto divide o custo alto pelo MAU baixo.
- Avisos: preço velho, métrica sem uso informado, taxa única.
- Fica de fora: imposto, IOF e câmbio do cartão, crédito promocional, desconto negociado, plano anual pago adiantado. Diga isso no relatório.

## O que ficou sem fonte oficial em 2026-12-11
Linhas com valor vazio ou com a parte não conferida escrita na própria linha:
- Stripe: adicional de cartão internacional e taxa de contestação (a página de preços não mostra mais) [STRIPE-INTL, STRIPE-DISPUTE].
- Mercado Pago: taxa do pagamento com saldo [MP-SALDO]; a taxa da conta pode ser outra que a padrão, e o FAQ da página diverge da tabela no cartão em 30 dias [MP-CREDITO-30].
- Firebase: o alto de leitura e escrita do Firestore por região (a tabela só carrega por JavaScript) [FB-FS-READS, FB-FS-WRITES]; preço por GB de Cloud Storage.
- Pix para pessoa jurídica: cada banco define a tarifa [PIX-PJ].

Sem linha no CSV, de propósito:
- Expo EAS Enterprise: preço sob consulta (os US$1.000 da página são crédito de build, não mensalidade).
- SendGrid: a página não publica a cota de e-mails dos planos pagos (só a mensalidade inicial).
- S3: preço por requisição de transição do lifecycle (tabela por JavaScript).
- Heroku: horas incluídas no Eco.
- RevenueCat, Google Maps Platform, Postmark e Mailgun: não pesquisados.
Para qualquer um desses, abra a página oficial na hora. Sem ela, não dê número.
