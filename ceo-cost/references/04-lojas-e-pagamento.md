# Lojas e pagamento

Consultado em 2026-12-11. Números em `data/fees.csv`, com fonte. Reabra antes de afirmar.

## Contas de loja
- Apple Developer Program: anuidade (linha APPLE-DEV em `data/pricing.csv`).
- Google Play Console: taxa única de registro (PLAY-REG). Não é mensal.

## Comissão da loja sobre venda digital
- **Apple.** Small Business Program: 15% para quem fez até 1 milhão de USD de proceeds no ano anterior ou é novo, com inscrição [APPLE-SBP]. Assinatura: 30% no primeiro ano e 15% depois de 1 ano do mesmo assinante [APPLE-SUB-Y1, APPLE-SUB-Y2]. Fora disso, 30% pelo contrato do Apple Developer Program [APPLE-STD]. **Vitrine Brasil** tem regra própria para quem aceitou o contrato mais recente: com o IAP da Apple, 26% fora de programa (21% de comissão mais 5% de processamento) e 15% no Small Business Program ou em assinatura depois do primeiro ano (10% mais 5%); com pagamento alternativo, sai sem os 5% [APPLE-BR-STD, APPLE-BR-SBP]. Pergunte se o dono já aceitou o contrato novo antes de usar essas linhas.
- **Google Play.** 15% no primeiro 1 milhão de USD de receita no ano e 30% acima; assinatura 15% [PLAY-1M, PLAY-OVER1M, PLAY-SUB]. Modelo novo em alguns mercados (EEE, Reino Unido e EUA desde 30/06/2026; Austrália e Japão desde 30/09/2026) com taxas diferentes [PLAY-NEW-SUB]. Usuários no Brasil seguem o modelo antigo na data da consulta; confira se o app vende nesses mercados.
- Pergunta-chave: o app vende bem digital (assinatura, crédito, conteúdo) dentro do app? Se sim, a regra da loja define como cobrar; se vende serviço físico ou fora do app, gateway direto vale.

## Gateway de pagamento no Brasil
- **Stripe.** Cartão nacional com percentual mais valor fixo; Pix liberado nas configurações da conta; boleto com valor fixo [STRIPE-*]. O adicional de cartão internacional e a taxa de contestação sumiram da página de preços em 2026-12-11: ficam "não verificado" até o painel da conta mostrar.
- **Mercado Pago.** Cartão com taxa que cai quanto maior o prazo de recebimento; Pix mais barato e boleto com valor fixo [MP-*]. Em 2026-12-11 a tabela da página dizia 2.95% para receber em 30 dias e o FAQ da mesma página ainda dizia 3.98% a 4.98%: use a faixa e confira na conta. A taxa da conta pode ser outra: peça o simulador da conta.
- **Pix.** O Banco Central proíbe tarifa para pessoa natural no envio; para pessoa jurídica cada banco define [PIX-PF, PIX-PJ].

## Estimar
```bash
python3 scripts/estimate.py --fee PLAY-1M --fee APPLE-SBP --use receita=8000-12000
python3 scripts/estimate.py --fee STRIPE-CARD --use receita=20000 --use transacoes=400
```
Receita da loja em USD, gateway em BRL: totais separados.

## Alavancas
[LOJA-SBP] inscrever no Small Business Program. [PAG-PIX] Pix fora da loja. [PAG-PRAZO] prazo maior no Mercado Pago. Mudar como o app cobra dentro da loja é regra de loja: veja ceo-ship, se instalada, e não prometa economia sem conferir a diretriz da loja.
