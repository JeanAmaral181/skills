# 05. Aprendizados: modelo

Os aprendizados são do projeto, não da skill: a skill instalada é compartilhada entre projetos e é sobrescrita no update. Por isso o log fica no repo do app, em `.ceo/bug-bash/aprendizados.md`, fora do git (política de escrita no `SKILL.md`, passo 0). Se o repo tem o arquivo antigo `.ceo/aprendizados.md`, leia os dois e grave só no novo. Com `read_only: true`, não grave: as linhas novas vão no fim do relatório, no chat, para o dono guardar.

**Primeira rodada num repo:** se o arquivo não existe, copie o bloco abaixo para lá e preencha "Onde este app costuma quebrar" com os padrões de `06-aprendizados-exemplo.md` que se aplicam à stack. Eles são semente: viram linha do projeto só depois de testados nele.

Formato de cada linha: `- [AAAA-MM-DD] padrão → onde procurar da próxima vez (evidência)`.
- **padrão:** o defeito em termos que se repetem em outra tela, não o bug de um dia.
- **onde procurar:** a busca ou o passo que acha o próximo (arquivo, grep, tela, ação).
- **evidência:** print, PR ou sessão de onde veio. Sem evidência, não entra.

Se um tipo de defeito aparece 2 vezes, ele vira regra do projeto (um grep ou lint em `.ceo/bug-bash/` ou no CI do app, não no `ugly_scan.py` instalado, que é sobrescrito no update; regra que serve a qualquer app vira sugestão ao usuário, sem dado do projeto; nunca PR público por conta própria) ou charter novo nas notas do projeto.

---

```markdown
# Aprendizados de bug deste app

Formato: `- [AAAA-MM-DD] padrão → onde procurar da próxima vez (evidência)`.

## Onde este app costuma quebrar

- [AAAA-MM-DD] Exemplo fictício: botão "Pagar" aceita dois toques e cria dois pedidos → toda ação que escreve: duplo toque e duplo POST paralelo, contar linhas no banco (print da sessão 1).

## Falsos positivos que já enganaram

## Atalhos de ambiente que funcionam

## Charters que renderam mais
```
