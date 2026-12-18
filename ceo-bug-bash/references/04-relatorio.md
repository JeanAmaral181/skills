# 04. Bug e relatório

## Um bug
- Título: o que o usuário vê, não a causa ("Valor do pedido aparece R$ 1234.5").
- Passos mínimos (com conta e dado usados), esperado, observado.
- Evidência: caminho do print/vídeo do momento.
- Oráculo: qual (Product, Image, World...).
- Severidade proposta e porquê. Causa provável `arquivo:linha` marcada como hipótese até o teste provar.
- "Já existia" quando não veio da última mudança.
- Como foi confirmado: reprodução, leitura do código ou só suspeita.

## Severidade
A escala P0 a P3 é uma só na família; dona: `ceo-mobile-qa/references/11-relatorio-ceo.md`, seção "Prioridade". Resumo para funcionar sem ela: **P0** perde dado, cobra errado, vaza dado de outro usuário, crash no fluxo principal, falha de segurança (sempre); **P1** função importante quebrada, dado velho até refresh, erro sem mensagem; **P2** função secundária ou layout quebrado em fonte grande; **P3** cosmético (sobe de prioridade se aparece em toda tela, oráculo Image).

## Relatório ao CEO
1. Uma frase: quantos bugs, quantos corrigidos, se dá para soltar.
2. Corrigidos: lista curta por severidade, o que o usuário via antes, PR.
3. Decisões que são suas: o que é regra de produto e não bug, com o porquê em 1 linha (registro agendado no passado que nunca fecha, pedido com dois vendedores quando a tela mostra um, lista vazia porque o padrão é opt-in, saldo de créditos x plano contratado, exclusão de conta sem reautenticação).
4. Não testado: o que ficou de fora e por quê.
5. Notei, não mexi: até 3.
Sem código, sem narrar o processo. Erro e risco completos.
