# ADR-0010 — Demonstração do README em SVG gerado pelo Rich, não em GIF

- **Status:** aceito
- **Data:** 2026-12-06

## Contexto

O plano da Fase 1 (Task 12, Passo 3) pedia um GIF de `scan` e `anonymize`, gravado por
ferramenta que rode no Windows e seja reproduzível por script versionado. Nesta máquina, o
Controle de Aplicativo do Windows já bloqueou executáveis antes (erro 4551), e as ferramentas
de GIF de terminal dependem de binários externos (`ttyd`, `ffmpeg`). A conferência "quadro a
quadro" de um GIF é visual e manual.

## Decisão

A demonstração é `docs/img/demo.svg`, gerada por `examples/gerar_demo.py` com o próprio Rich
(`Console(record=True)` + `save_svg`). O script roda a CLI no mesmo processo, trocando só
`cli.criar_console` por um console fixo (largura 100, truecolor, `legacy_windows=False`).
`tests/test_demo.py` garante que nenhum valor do CSV de exemplo aparece na imagem.

## Alternativas consideradas

| Alternativa | Prós | Contras | Por que não |
|---|---|---|---|
| GIF com VHS | Animado, roteiro `.tape` versionado | Depende de `ttyd`/`ffmpeg`; sujeito ao bloqueio 4551; conferência visual | Risco de ambiente e de auditoria |
| Captura de tela manual | Rápida | Não reproduzível | Fere o critério do plano |
| SVG por subprocesso | Não depende de nome interno | No Windows, pipe → sem cor (legacy) e CRLF apaga as linhas | Resultado depende da máquina (medido) |

## Consequências

- **Positivas:** sem ferramenta nova; 35 KB (sem exceção ao limite de 500 KB); mesmo SVG
  byte a byte entre execuções; a ausência de vazamento é verificada por teste em todo CI.
- **Negativas / custos aceitos:** imagem estática, menos chamativa que um GIF; o script
  depende do nome `cli.criar_console` (quebra com erro claro se mudar); uma nova versão do
  Rich pode mudar os bytes do SVG, por isso o teste não compara bytes.
- **O que revisitar e quando:** se o README pedir animação depois da v0.1.0, reavaliar o
  VHS numa máquina sem o bloqueio 4551.
