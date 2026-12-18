# Permissões: pedir na hora certa (permission priming)

Pedido de permissão faz parte da primeira vez: o alerta do sistema aparece uma vez só e não explica nada. Pedido na hora errada vira "negado" permanente, e o recurso some para aquele usuário. Fontes consultadas em 2026-12; Expo na versão "latest" = SDK 58.

## Regras (com fonte)

| # | Regra | Fonte |
|---|---|---|
| 1 | Peça quando a pessoa usa o recurso pela primeira vez, não na abertura. Exceção: o app não funciona sem o dado (ex.: navegação e localização). | Apple HIG Privacy: "Avoid requesting permission at launch unless the data or resource is required for your app to function"; Android: "Ask for a permission in context" |
| 2 | O próprio onboarding só pede permissão se o app precisa dela "before it can function", e explica o porquê. | Apple HIG Onboarding |
| 3 | Texto de propósito (`NS*UsageDescription`, `infoPlist` do `app.json`): frase completa, voz ativa, com ponto, dizendo o benefício. Ruim: "Microphone access is needed for a better experience." | Apple HIG Privacy |
| 4 | Fórmula do texto de contexto: "[app] quer acessar [recurso] para que você possa [benefício]". Dar o motivo aumentou a aceitação. | NN/g Permission Requests (Tan et al., CHI '14) |
| 5 | Tela de contexto antes do alerta (pre-alert) só se for essencial. No iOS: um único botão, "Continuar" ou "Próximo", nunca "Permitir", sem fechar nem cancelar. No Android, a UI educativa sempre pode ser cancelada ("Agora não") e só aparece quando `shouldShowRequestPermissionRationale()` é true. | Apple HIG Privacy; Android Request runtime permissions |
| 6 | Notificação no iOS: o alerta só aparece na primeira chamada. Peça depois de uma ação que dá sentido (ex.: fez o 1º pedido e quer acompanhar a entrega). Alternativa: autorização provisória (`ios: { allowProvisional: true }` no Expo), que não mostra alerta e entrega em silêncio na Central de Notificações; aí pode pedir no primeiro launch. | Apple, Asking permission to use notifications; Expo Notifications |
| 7 | Notificação no Android 13+: `POST_NOTIFICATIONS`, desligada por padrão em instalação nova. No Expo, o alerta só aparece depois de existir 1 canal (`setNotificationChannelAsync` antes do pedido e antes de `getExpoPushTokenAsync`). Boa prática Android: esperar a pessoa se familiarizar, disparar por ação (sino, seguir alguém). | Expo Notifications; Android Notification runtime permission |
| 8 | Negou duas vezes no Android = negação permanente, o diálogo não volta. No iOS, negou uma vez = só nos Ajustes. Por isso: leia o status antes (`get*PermissionsAsync`) e, com `canAskAgain === false`, mostre o porquê e um botão para `Linking.openSettings()`. | Android Request runtime permissions; Expo `PermissionResponse.canAskAgain`; NN/g Permission Requests |
| 9 | Não insista. Link para Ajustes é para quem tentou usar o recurso e precisa dele, não para pressionar quem negou. | Android (comentário da página: "Don't link to system settings in an effort to convince the user"); NN/g |
| 10 | Localização: primeiro em uso (foreground), background só depois e só se o recurso precisa. | Expo Location: "Foreground permissions should be granted before asking for the background permissions" |
| 11 | Galeria com `expo-image-picker`: abrir a galeria não exige pedido de permissão (exceto vídeo no iOS em modo Passthrough). Pedido sobrando é um alerta a mais sem motivo. | Expo ImagePicker |
| 12 | Rastreamento (ATT, `expo-tracking-transparency`): sem incentivo, sem tela que imita o alerta, sem destacar o "Permitir". Isso leva a rejeição na App Store. | Apple HIG Privacy, Tracking requests |

**Conflito entre fontes:** Apple proíbe cancelar no pre-alert e o Android manda ter "Agora não". Siga cada plataforma: no iOS o pre-alert só existe se for essencial, com um botão; no Android, use a UI de rationale cancelável.

## API no Expo (SDK 58)

| Recurso | Ler status | Pedir | Hook |
|---|---|---|---|
| Notificação | `Notifications.getPermissionsAsync()` | `Notifications.requestPermissionsAsync({ ios: {...} })` | — |
| Localização | `Location.getForegroundPermissionsAsync()` | `Location.requestForegroundPermissionsAsync()` / `requestBackgroundPermissionsAsync()` | `Location.useForegroundPermissions()` |
| Câmera e microfone | (via hook) | (via hook) | `useCameraPermissions()`, `useMicrophonePermissions()` → `[permission, requestPermission, getPermission]` |
| Galeria | `ImagePicker.getMediaLibraryPermissionsAsync()` | `ImagePicker.requestMediaLibraryPermissionsAsync()` | `ImagePicker.useMediaLibraryPermissions()` |
| Rastreamento | `getTrackingPermissionsAsync()` | `requestTrackingPermissionsAsync()` | `useTrackingPermissions()` |
| Ajustes do app | — | `Linking.openSettings()` (react-native ou expo-linking) | — |

`PermissionResponse`: `status` (`granted` / `denied` / `undetermined`), `granted`, `canAskAgain`, `expires`. No iOS, notificação tem `ios.status` (inclui `PROVISIONAL`); a doc manda usar `ios.status` em vez do `status` da raiz. Os hooks aceitam `{ request: true }`, que pede ao montar: no layout raiz isso é pedido na abertura. `expo-contacts`: `requestPermissionsAsync` está depreciado no SDK 58 (vem de `expo-contacts/legacy`); confira a doc da versão do app.

## Fluxo recomendado

```
toque no recurso
  └─ get*PermissionsAsync()
       ├─ granted ............................ usa o recurso
       ├─ undetermined ....................... (pre-alert só se essencial) → request*PermissionsAsync()
       └─ denied
            ├─ canAskAgain true (Android) .... rationale cancelável → request*PermissionsAsync()
            └─ canAskAgain false ............. explica + botão "Abrir Ajustes" (Linking.openSettings) e segue sem o recurso
```

O app continua útil sem a permissão ("degrade gracefully", Android). Ao voltar dos Ajustes (`AppState` volta para `active`), leia o status de novo.

## O que o `scripts/onboarding_scan.py` acha aqui

`permissao-na-abertura` (regra 1), `pedido-sem-checar` (regra 8), `negado-sem-ajustes` (regra 8), `canal-depois-do-pedido` (regra 7, na mesma função). Não acha: texto de propósito ruim no `app.json`, pre-alert com botão "Permitir", canal criado em outro arquivo. Esses saem lendo o código e o `app.json`.

## Fontes (consultado em 2026-12)

- https://developer.apple.com/design/human-interface-guidelines/privacy
- https://developer.apple.com/design/human-interface-guidelines/onboarding
- https://developer.apple.com/documentation/usernotifications/asking-permission-to-use-notifications
- https://developer.android.com/training/permissions/requesting
- https://developer.android.com/develop/ui/views/notifications/notification-permission
- https://www.nngroup.com/articles/permission-requests/
- https://docs.expo.dev/versions/latest/sdk/notifications/
- https://docs.expo.dev/versions/latest/sdk/location/
- https://docs.expo.dev/versions/latest/sdk/camera/
- https://docs.expo.dev/versions/latest/sdk/imagepicker/
- https://docs.expo.dev/versions/latest/sdk/tracking-transparency/
- https://docs.expo.dev/versions/latest/sdk/contacts/
- https://reactnative.dev/docs/linking#opensettings
