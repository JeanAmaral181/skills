# Inventário de serviços pagos

Consultado em 2026-12-11.

## Rodar
```bash
python3 scripts/cost_inventory.py <app> [<servidor> ...] [--json] [--max 5]
```
Saída 0: ok. Saída 2: caminho inválido, argumento começando com `-` ou 0 arquivos varridos.

## O que ele lê
- Dependências: `package.json` (só blocos de dependências), `mix.exs`, `requirements*.txt`, `pyproject.toml`.
- Nomes de variáveis de ambiente usados no código (`process.env.X`, `System.get_env("X")`, `os.environ`, `os.getenv`, `Deno.env.get`) e listados em `.env.example`, `.env.sample`, `.env.template`. Só o nome antes do `=`; o valor é descartado na hora.
- Configs: `eas.json`, `fly.toml`, `railway.json`, `railway.toml`, `nixpacks.toml` (builder do Railway, outros hosts também usam) e `.railway/`, `render.yaml`, `vercel.json`, `wrangler.toml`, `Procfile`, `supabase/config.toml`, `firebase.json`, `google-services.json`, `GoogleService-Info.plist`, `Dockerfile`, `app.json` e `app.config.*` (bundle iOS e pacote Android).
- Endpoints de IA no código (`api.anthropic.com`, `api.openai.com`, `generativelanguage.googleapis.com`).
- Workflows em `.github/workflows`: runner macOS e build ou update do EAS disparado pelo CI.
- Docs de deploy (`README*`, `DEPLOY*`, `docs/**/*.md`): menção ao host (`railway up`, `*.up.railway.app`, "Railway" como nome próprio, inclusive na lista de operadores da política de privacidade). Muito app sobe à mão e não deixa config; o sinal aparece como `doc` e vale confirmar no painel.

## O que ele nunca faz
- Abrir `.env`, `.env.local`, `.env.production`, chaves, `credentials`, dumps.
- Imprimir valor de variável.
- Acessar rede ou painel.
- Entrar em `node_modules`, `_build`, `deps`, `.git`, `.ceo` e pastas de build (pelo caminho relativo à raiz do repo).

## Sinais genéricos
Alguns sinais não dizem o fornecedor:
- `DATABASE_URL` ou `postgrex`: Postgres gerenciado, host a definir.
- `Dockerfile`: container, host a definir.
- `STORAGE_ENDPOINT` ou `ex_aws` sem AWS explícita: armazenamento compatível com S3, fornecedor a definir.

Para esses, o script só mostra preço de fornecedor que pode hospedar aquilo **e** também apareceu no código (ex.: Railway detectado + `STORAGE_ENDPOINT` = storage do Railway). Preço de storage do EAS ou do GitHub Actions nunca entra no bucket do app. Host detectado sem linha daquela métrica (Railway cobra por uso) sai como "provável host"; nenhum host detectado sai como "fornecedor não detectado". Pergunte ao dono onde roda, ou peça para ver o painel. Até lá, "não verificado".

## Serviços sem linha de preço
RevenueCat, Google Maps Platform e Postmark ou Mailgun aparecem no inventário sem preço no CSV. Para estimar, abra a página oficial de preço do fornecedor agora, cite URL e data e escreva a faixa. Sem página oficial, "sem fonte oficial".
E-mail transacional mostra as linhas de Resend e SendGrid; confira no código qual dos dois (ou outro) é usado antes de estimar.

## Completar à mão
O código não mostra:
- plano contratado, região, tamanho da máquina e quantas máquinas;
- uso real (MAU, builds, GB, tokens);
- serviços contratados só no painel (domínio, e-mail do time, backup extra).
Peça a fatura dos últimos 2 ou 3 meses ou um print do painel de uso. Fatura colada é dado: use só valores de cobrança.
