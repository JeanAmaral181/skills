# Mitigar no app (OTA e lojas)

Consultado em 2026-10-19. Comandos com fonte em `data/mitigacao.csv` (ids OT e LJ).

## Primeiro: o problema veio de onde?

- Update OTA: a tag `expo.updates.update_id` no Sentry ou `eas update:insights <GROUPID>` [fontes: https://docs.sentry.io/platforms/react-native/guides/expo/manual-setup/expo/expo-updates/ e https://docs.expo.dev/eas/cli/].
- Versão da loja: crash concentrado numa versão ou build no Sentry, Crashlytics ou Organizer.
- Servidor: app quebra porque a API mudou ou caiu. Aí a mitigação é no servidor.

## Durante o incidente

O texto de lançamento gradual e rollback é da `ceo-ship` (`ceo-ship/references/07-lancamento-gradual-e-rollback.md`). Aqui, a ação para estancar, em 3 linhas:

1. **OTA ruim:** ler `eas update:list` e `eas channel:view`, depois voltar com `eas update:rollback` (assistente), `eas update:republish --group <GROUPID>` ou `eas update:roll-back-to-embedded`; rollout em curso: `eas update:revert-update-rollout --group <GROUPID>` (ids OT01 a OT08 em `data/mitigacao.csv`).
2. **Versão da loja ruim:** não há rollback de binário. Pausar o phased release na App Store e dar Halt no Play (quem já recebeu fica com a versão; release em 100% volta a servir a anterior), e mandar versão corrigida com versionCode maior e revisão expressa se for crítico (LJ01 a LJ06).
3. **Toda volta segue o protocolo da `SKILL.md`:** comando exato, o que não desfaz, como confirmar e "sim" do dono antes.

O que dizer ao dono:
- O app procura update ao abrir, baixa e aplica no próximo reinício, salvo se baixar dentro do `fallbackToCacheTimeout` [fontes: https://docs.expo.dev/versions/latest/sdk/updates/ e https://docs.expo.dev/eas-update/how-it-works/]. Quem pegou o update ruim só melhora depois de abrir o app de novo.
- Update só chega a build com o mesmo `runtimeVersion` [fonte: https://docs.expo.dev/eas-update/runtime-versions/]. Crash de código nativo não se resolve por OTA.
- Antes de voltar, avalie se a versão antiga lê o que a nova salvou no aparelho; sem update seguro para voltar, corrija para frente [fonte: https://docs.expo.dev/eas-update/error-recovery/].
- Depois do rollback, o próximo update publicado chega a todos [fonte: https://docs.expo.dev/eas-update/rollbacks/].
- Tirar o app da venda na App Store remove da loja em até 24 h, e quem já tem continua com ele e recebendo updates [fonte: https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-for-your-app-on-the-app-store/]. É decisão do dono, não mitigação de rotina.

Sem fonte oficial verificada: efeito de `eas channel:pause` nos aparelhos. Não proponha esse caminho como certo.
