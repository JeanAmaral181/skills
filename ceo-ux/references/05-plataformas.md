# Plataformas: iOS 26 e Android Material 3 Expressive

Regra de ouro: cada plataforma com o seu idioma. Um app que leva o visual do iOS para o Android, ou o contrário, parece estrangeiro nos dois.

## iOS 26+: Liquid Glass

Dono do tema: `visual/liquid-glass.md` (onde usar e onde não, `expo-glass-effect`, `NativeTabs`, fallback, contraste, iOS 27). A regra que cabe aqui: só na camada de navegação e em controles flutuantes, nunca em conteúdo nem vidro sobre vidro; no Android, nada de blur imitando o iOS (`visual/vidro-e-blur.md`). App em SwiftUI puro: `.glassEffect(_:in:)`, `GlassEffectContainer`, `.buttonStyle(.glass)`, `safeAreaBar` e `backgroundExtensionEffect()`.

## Android: Material 3 Expressive

**Por que é "o Android mais bonito" com base em dado:** o Google fez 46 estudos com mais de 18 mil participantes. Os usuários acharam os elementos-chave até 4x mais rápido, a faixa de 18 a 24 anos preferiu em até 87%, e usuários com 45+ chegaram à velocidade dos mais jovens. O próprio Google avisa que expressividade não pode quebrar padrão de usabilidade.
Fonte: https://design.google/library/expressive-material-design-google-research

**O que muda:**
- **Motion por spring**, com `MotionScheme.expressive()` no Compose. Tem specs *spatial* (posição e tamanho) e *effects* (cor e opacidade).
- **35 formas novas** com shape morph.
- **Componentes novos ou atualizados**: button groups, split button, FAB menu, toolbars e loading indicator expressivo.
- **Cor dinâmica** (Material You) quando o produto permite.

**React Native:**
- `react-native-bottom-tabs` (Callstack) declara estilo Material 3 Expressive nativo no Android: https://oss.callstack.com/react-native-bottom-tabs/docs/guides/android-native-styling
- Springs do Reanimated 4 para imitar o motion (`withSpring` com damping e duração).
- React Native Paper v6 alpha tem tokens de spring, mas não encontramos suporte declarado a Expressive. Não prometa o que a lib não entrega.

**Fontes abertas para consultar M3:** o site m3.material.io vem vazio por fetch. Use os `.md` do repo `material-components-android` ou o Android Developers (`data/market-sources.csv`, M06 e M07).

## Comum aos dois

| Item | iOS | Android |
|---|---|---|
| Alvo de toque mínimo | 44x44pt | 48x48dp |
| Tamanho de fonte | Dynamic Type | `sp`, respeitando a escala do sistema |
| Voltar | swipe da borda | botão ou gesto do sistema, que fecha sheet antes de sair da tela |
| Navegação principal | tab bar (até 5) | navigation bar (3 a 5 destinos) |
| Haptics | `UIFeedbackGenerator` | `performAndroidHapticsAsync`; a doc do Expo desaconselha `impactAsync` no Android |
