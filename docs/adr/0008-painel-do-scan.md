# ADR-0008 — Painel do `scan` no terminal

- **Status:** aceito
- **Data:** 2026-12-05

## Contexto

O formato `table` do `scan` imprimia uma tabela crua, sem hierarquia visual nem destaque para
o risco. O primeiro contato com o projeto acontece no terminal (GIF do README, demonstrações),
então o resultado é também a vitrine. A seção 5.5 do
[design da Fase 1](../design/2026-11-18-fase-1-design.md) descrevia só a tabela. O
[design do painel](../design/2026-12-05-painel-do-scan-design.md) detalha a mudança.

## Decisão

O formato `table` passa a imprimir um painel Rich: cabeçalho, cartão de risco (nível em texto
e cor, com o motivo), contadores por tipo, a tabela por coluna e o próximo passo sugerido. Um
só renderizador atende a tela e o `--output`, que continua sem cor e com largura fixa. O JSON
(`schema_version: 1`), as opções da CLI e os códigos de saída não mudam.

## Alternativas consideradas

| Alternativa | Prós | Contras | Por que não |
|---|---|---|---|
| Relatório HTML | Compartilhável | Fora do escopo da Fase 1; pede template e escape de conteúdo vindo do arquivo | Fica para a Fase 2 |
| TUI com Textual | Interativo | Dependência pesada para uma ferramenta que roda e termina; ruim em CI e difícil de testar | Custo maior que o ganho |

## Consequências

- **Positivas:** primeira impressão profissional sem dependência nova (Rich já está no lock);
  o risco aparece em texto e em cor.
- **Negativas / custos aceitos:** a primeira linha da saída mudou, então quem lia a saída em
  texto deve usar o JSON, que é o contrato estável. O texto escrito por nós usa só caracteres
  do cp1252; as bordas ficam com o Rich, que as troca por ASCII nesse console.
  O caminho digitado é ecoado no próximo passo, e só o que os detectores reconhecem é
  mascarado (um diretório com nome de pessoa aparece). Dígitos de largura total não são
  detectados pelos detectores: limite conhecido, fora do escopo; o caminho copiável aceita só
  ASCII, então eles caem no comando genérico.
- **O que revisitar e quando:** relatório HTML compartilhável na Fase 2.
