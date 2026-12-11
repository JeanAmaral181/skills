# Fidelidade ao design: pixel perfect com número

Use quando a tela tem que sair igual ao design (frame do Pencil, Figma, imagem ou print) e antes de dizer "ficou igual". Troca opinião por número: a porcentagem de pixels diferentes entre o design e a tela rodando, no mesmo tamanho. Método da skill `pixel-perfect` (se instalada, use-a direto no painel web; ela traz o script de captura por CDP). Aqui está o mesmo método também para o app no simulador.

## Fluxo
```
1 Referência   exportar o frame num tamanho conhecido + o spec (cores, px, fontes)
2 Implementar  a partir do spec exportado, não do olho
3 Capturar     a tela rodando no mesmo tamanho em pixels
4 Comparar     porcentagem de pixels diferentes (comando da seção 4)
5 Ler o diff   contorno de letra é piso; bloco vermelho é defeito
6 Medir        o que deslocou vira número (pt, px), não "parece torto"
```

## 1. Referência
- **Pencil:** `Export([frameId], "png", saida, {scale: N})` e `Export([frameId], "html-tailwind", spec)` pelo MCP do Pencil. O `html-tailwind` é o spec: hex, px e fonte exatos. Leia o spec, não a imagem.
- **Imagem ou print:** a própria imagem é a referência. `magick identify -format "%wx%h" referencia.png` dá o tamanho.
- **Escala:** app no iPhone exporta com `scale: 3` (a maioria dos iPhones atuais é @3x), painel web com `scale: 2`. A largura do frame em pt vezes a escala tem que dar a largura do print do aparelho.

## 2. Implementar
Do spec, com os tokens do projeto. Valor do spec que não existe no token vira pergunta (token novo ou arredondar para o mais próximo), nunca número solto no código.

## 3. Capturar a tela rodando
- **Painel web:** script da skill `pixel-perfect` (`capture.mjs --url ... --width ... --height ... --out captura.png`), mesmo tamanho CSS e escala 2.
- **App no simulador** (prefixo `ceo-`, pelo UDID): mesmo modelo de aparelho do frame, mesmo tema (claro ou escuro), mesmo texto e dados do design.
  ```bash
  xcrun simctl io <UDID> screenshot captura.png
  magick identify -format "%wx%h" captura.png referencia.png   # têm que bater
  ```
  Barra de status e indicador de home não existem no design: recorte os dois arquivos igual antes de comparar (`magick x.png -crop LxA+0+Y +repage x-corte.png`), com Y e A calculados em pt vezes a escala.

## 4. Comparar
```bash
# porcentagem exata de pixels diferentes (o 2% ignora diferença mínima de antialiasing)
magick referencia.png captura.png -compose difference -composite -separate \
  -evaluate-sequence max -threshold 2% -format "%[fx:mean*100]%% (%[fx:round(mean*w*h)] px)\n" info:
# imagem de diagnóstico: diferenças em vermelho sobre o original esmaecido
magick compare referencia.png captura.png diff.png
```
Conferido no ImageMagick 7.1.2: 25 pixels vermelhos num quadro branco de 100 saem como "25% (25 px)". Não use o número do `compare -metric AE` como porcentagem de pixels: nessa versão ele mede por canal (o mesmo caso dá 16,67) e erra quando um PNG é cinza e o outro colorido.

## 5. Ler o `diff.png`, não só o número
- **Vermelho só no contorno das letras:** é o piso. O motor de texto do design e o do aparelho nunca batem pixel a pixel. Pronto.
- **Bloco vermelho, borda dobrada, elemento inteiro deslocado:** defeito real. Corrija.

## 6. Medir o que deslocou
- Web: `document.querySelector(sel).getBoundingClientRect()` contra o spec.
- App: `onLayout` temporário no componente (ou o inspetor do React Native DevTools) dá x, y, largura e altura em pt; compare com o spec. Tire o `onLayout` depois.

## Limite
1% a 3% numa tela com muito texto passa, se o diff for só contorno de letra. Tela com pouco texto fica abaixo. Não persiga 0%: não existe. Relate o número **e** o que o diff mostrou. Referência medida pela skill `pixel-perfect` numa tela de login web real: 1,38% no desktop, 2,40% no mobile.

## Armadilhas
| Sintoma | Causa | Correção |
|---|---|---|
| `compare` reclama de tamanho diferente | Escala do export diferente da do aparelho | Exporte com a escala do aparelho (@3x no iPhone) |
| Diff inteiro vermelho | Tema, dado ou fonte diferentes do design | Mesmo tema, mesmo texto, fonte carregada antes do print |
| Faixa vermelha no topo e no rodapé | Barra de status e indicador de home | Recorte igual nos dois arquivos |
| Número bom, tela errada | Leu só o número | Abra o `diff.png` sempre |
| `compare -metric AE` dá 0 com diferença visível | Um PNG em escala de cinza e o outro colorido | Use o comando de porcentagem acima; ele compara canal por canal |
| Print pega o estado de carregando | Capturou cedo | Espere o dado (no web, `--wait-for`) |

Fonte: skill `pixel-perfect` (marketplaces `rodolfosilva` e `infleet`, `skills/pixel-perfect/SKILL.md`) e `xcrun simctl io --help`; ImageMagick `compare`: https://imagemagick.org/script/compare.php (consultado em 2026-12).
