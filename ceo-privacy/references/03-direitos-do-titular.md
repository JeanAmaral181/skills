# Direitos do titular e exclusão de conta

Consultado em 2026-10-19.

## O que o titular pode pedir (LGPD art. 18)

Confirmação de que você trata dados dele; acesso; correção; anonimização, bloqueio ou eliminação do desnecessário; portabilidade; eliminação do que foi tratado com consentimento; saber com quem você compartilhou; saber que pode negar o consentimento; revogar [fonte: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm]. O pedido é gratuito e, ao corrigir ou apagar, você avisa quem recebeu o dado (art. 18 §§5º e 6º) [fonte: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm].

## Prazos

| Norma | Prazo | Fonte |
|---|---|---|
| LGPD, acesso | formato simplificado na hora, ou declaração completa em até 15 dias do pedido (art. 19) | https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm |
| LGPD, cópia | com base em consentimento ou contrato, cópia eletrônica integral (art. 19 §3º) | https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm |
| ANPD, pequeno porte | prazo em dobro para pedidos do titular (Res. CD/ANPD nº 2/2022 art. 14) | https://www.in.gov.br/en/web/dou/-/resolucao-cd/anpd-n-2-de-27-de-janeiro-de-2022-376562019 |
| GDPR | 1 mês, prorrogável por mais 2 (art. 12(3)) | https://publications.europa.eu/resource/celex/32016R0679 |

A ANPD não tem, em 2026-10-19, regulamento próprio sobre direitos do titular; vale o texto da lei.

## Como atender um pedido (fluxo técnico)

1. **Confirme a identidade** pelo canal da conta (logado no app, ou e-mail da conta). Nunca mande dado para um contato novo que só diz ser o titular.
2. **Ache tudo da pessoa** pelo mapa de dados (`01-mapa-de-dados.md`): tabelas, arquivos, aparelho, SDKs (Sentry, Firebase, push).
3. **Consulta só leitura**, proposta antes e rodada com "sim" (`12-seguranca.md`).
4. **Responda** com `assets/resposta-titular-template.md`: rascunho para o dono enviar. O export vai em formato legível por máquina (JSON ou CSV) e por canal seguro, nunca colado no chat da skill.
5. **Registre** o pedido, a data e a resposta (sem o conteúdo exportado).

## Exclusão de conta (Apple e Google)

| Loja | Regra | Fonte |
|---|---|---|
| Apple | quem cria conta oferece a exclusão dentro do app; desativar não basta; sem exigir ligação ou e-mail | diretriz 5.1.1(v), https://developer.apple.com/app-store/review/guidelines/ |
| Apple | fácil de achar; pode ter confirmação e reautenticação; informar prazo e o que fica retido por lei; Sign in with Apple revoga o token pela REST API; vale para todos os países | https://developer.apple.com/support/offering-account-deletion-in-your-app/ |
| Google Play | caminho no app e link web público declarado no Console; apagar os dados ligados à conta e pedir o mesmo aos fornecedores; pode reter por segurança, fraude ou regulação, informando | https://support.google.com/googleplay/android-developer/answer/13327111 |
| Google Play | desativar ou congelar conta não conta como exclusão | https://support.google.com/googleplay/android-developer/answer/10144311 |

O que o backend apaga ou anonimiza, no mínimo: perfil, credenciais e tokens de sessão, push tokens, arquivos (fotos, documentos), dados em SDK que tenha API de exclusão (Crashlytics avisa que limpar o user id não apaga o histórico [fonte: https://firebase.google.com/docs/crashlytics/android/customize-crash-reports]). O que fica por obrigação legal (nota fiscal, por exemplo) fica separado e dito ao usuário.

## Sessão, logout e exclusão: o que costuma escapar

Achados de campo em app com servidor; cada um tem linha em `data/checks.csv`.

| Achado | Check | Correção | Fonte |
|---|---|---|---|
| Token de acesso segue valendo depois do logout (JWT sem revogação): edita perfil, abre socket e até exclui a conta | `MAN-LOGOUT` | lista de revogação por `jti`, id de sessão conferido no banco, ou prazo curto aceito pelo dono | https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html |
| Logout geral, exclusão ou bloqueio pelo admin não derrubam o socket aberto | `MAN-SOCKET` | `disconnect` no tópico do id do socket do usuário, com teste | https://phoenix.hexdocs.pm/Phoenix.Socket.html |
| Push e último toque da conta que saiu chegam à próxima conta no mesmo aparelho | `MAN-PUSH` | ver "No logout" abaixo | https://docs.expo.dev/versions/latest/sdk/notifications/ |
| Exclusão só com o token, sem reautenticar | `MAN-REAUT` | decisão do dono; a Apple aceita reautenticação | https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html |
| Job agendado com id da conta apagada segue na fila | `MAN-JOB` | cancelar os jobs da conta na transação da exclusão | LGPD art. 16, https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm |

O logout encerra a sessão no servidor e todos os ids da mesma sessão juntos, não só no aparelho [fonte: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html].

**No logout (app):** (1) remover o push token no servidor com limite de tempo (ex.: 3 s); (2) apagar o token no FCM, também com limite, mesmo que o passo 1 falhe; (3) limpar a Central (`dismissAllNotificationsAsync`) e o último toque (`clearLastNotificationResponseAsync`); (4) limpar SecureStore e cache local. Um token por aparelho e por conta: quem alterna duas contas no mesmo celular só recebe push da logada, e isso não é bug.

## App com dois papéis (lojista e cliente)

- **Lojista apaga a conta:** o histórico de pedidos do cliente com ele some em cascata. O cliente perde registro que pode precisar. Decisão do dono com advogado: anonimizar o lado que saiu e manter o do outro (`MAN-CASC`).
- **Cliente apaga a conta:** nome e e-mail seguem no cadastro que o lojista fez dele. A exclusão precisa alcançar esses cadastros ou a política diz o que fica e por quê (`MAN-RESID`) [fonte: https://support.google.com/googleplay/android-developer/answer/13327111].
- **Contas duplicadas da mesma pessoa:** mesmo nome, e-mails diferentes. Pedido de titular e exclusão buscam por todos os identificadores que ela der, com identidade confirmada em cada conta; nunca juntar contas sem pedido (`MAN-DUP`).

Implementação típica:
- **App:** item "Excluir conta" em Conta ou Perfil, tela que explica o que some e o que fica, confirmação, chamada autenticada, e o mesmo "No logout" de cima.
- **Phoenix:** rota `delete "/me"` (ou equivalente) no escopo autenticado, contexto `Accounts.delete_user/1` numa transação (`Ecto.Multi`) que também cancela os jobs agendados da conta, job para arquivos e fornecedores, e `disconnect` dos sockets do usuário depois do commit. **Node:** mesmo desenho com o ORM do projeto.
- **Web:** página pública com o mesmo fluxo, para o Play.
- **Prova:** teste automatizado do endpoint e uma conta descartável apagada de ponta a ponta (`ceo-mobile-qa`, se instalada).

`scripts/pii_scan.py` aponta `PRV-CTA` (app sem caminho) e `PRV-CTA2` (servidor sem endpoint). Não achar não prova que não existe: confira o nome que o projeto usa.
