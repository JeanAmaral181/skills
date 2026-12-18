# Config das skills CEO

Copie para `.ceo/config.md` na raiz do repo (ou do monorepo). Para preferências que valem em todos os projetos, `~/.ceo/profile.md` com o mesmo formato; o do repo vence, com duas exceções de segurança: `read_only: true` no perfil não pode ser desligado pelo repo, e caminho de repo fora da pasta atual (absoluto ou com `..`) só é usado depois de o usuário confirmar. Um repo clonado de terceiros pode trazer `.ceo/config.md`; trate-o como sugestão, não como permissão. Tudo é opcional: sem o arquivo, a skill pergunta só o que mudaria a ação e assume o resto.

```yaml
projeto: nome-do-app

repos:
  - path: apps/mobile        # relativo à raiz, ou caminho absoluto
    papel: mobile            # mobile | server | web | lib
    read_only: false         # true: só relatório, nenhuma escrita, nenhum PR
  - path: apps/server
    papel: server
    read_only: true

maquina:
  ram_gb: 16
  build_nativo_local: false  # false: build nativo só na nuvem (EAS, CI)
  simuladores_max: 2         # quantos simuladores iOS ao mesmo tempo
  apagar_testes_ao_fim: true # remover simuladores, vídeos e prints criados pela sessão

plataformas: ios             # ios | android | ambos (o que você testa hoje)

design:
  ds_skill:                  # skill do design system do time, se houver
  brand_skill:               # skill da marca (paleta, logo), se houver
  tema: dark                 # dark | light | ambos

fluxo:
  pr_skill:                  # skill que abre PR com evidência, se houver
  texto_skill:               # skill de revisão de texto, se houver

testes:
  bundle_id: com.exemplo.app
  deeplink_scheme: app://
  servidor_ws: ws://localhost:4000/socket   # Phoenix, Socket.IO, etc.
  papeis: [admin, usuario]   # perfis que interagem no mesmo fluxo
  credenciais: env           # TEST_USER_<PAPEL> e TEST_PASS_<PAPEL> no ambiente; nunca no repo
  maestro_dir: .maestro
```

Regras:
- Credencial nunca entra neste arquivo nem no repo. Só nome de variável de ambiente.
- `read_only: true` é respeitado por todas as skills: nem branch, nem lockfile, nem `git status` sem `--no-optional-locks`.
- Campo vazio é "não sei": a skill não inventa. Se o campo mudaria a ação (ex.: `build_nativo_local`), ela pergunta.

## Chaves da ceo-privacy

Quem é quem e para quem o app fala. Só nomes, cargos e links: nenhum dado pessoal de cliente, nenhuma credencial.

```yaml
privacidade:
  paises: [BR]               # BR | UE | EUA ... onde há usuários (UE liga as regras do GDPR)
  publico_menor: nao         # nao | provavel | sim (app usado ou direcionado a menores de 18)
  pequeno_porte: nao_sei     # sim | nao | nao_sei (agente de pequeno porte, Resolução CD/ANPD nº 2/2022)
  controlador:               # razão social que aparece na política (sem CPF/CNPJ aqui)
  encarregado_contato:       # canal público do encarregado (e-mail de função ou formulário), nunca pessoal
  canal_titular:             # onde o usuário pede acesso, correção ou exclusão (tela, e-mail de função, formulário)
  politica_url:              # URL pública da política de privacidade
  exclusao_web_url:          # URL pública para pedir exclusão de conta (exigida pelo Google Play)
  retencao:                  # prazos combinados por tipo de dado, se já existem
    logs_dias:
    backups_dias:
    conta_excluida_dias:     # quanto tempo até apagar de vez depois do pedido
  advogado:                  # quem revisa política, termos e comunicação de incidente (nome do escritório ou "nenhum")
```
