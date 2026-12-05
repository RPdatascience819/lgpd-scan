# Painel do `scan` no terminal — design curto

Data: 2026-12-05 · Status: proposta · Muda a seção 5.5 do
[design da Fase 1](2026-11-18-fase-1-design.md) e precisa de ADR (ADR-0008).

## Intenção

Hoje o `scan` imprime uma tabela crua. A tabela funciona, mas não tem hierarquia visual nem
destaque para o risco. O usuário quer que o resultado apareça num **painel com cara
profissional**.

O primeiro contato de alguém com o projeto acontece no terminal: no GIF do README (Task 12) e
nas demonstrações. O painel é o que dá a primeira impressão, por isso entra **antes da
Task 12**.

## Metas

O formato `table`, que é o padrão do `scan`, passa a imprimir um painel com quatro partes:

1. **Cabeçalho:** nome do arquivo e número de linhas.
2. **Cartão de risco:** nível em texto e em cor (ALTO vermelho, MÉDIO amarelo, BAIXO azul,
   NENHUM verde), com uma linha de motivo. O motivo é derivado das mesmas regras do risco
   (ADR-0007). Exemplos: "CPF com confiança alta"; "dados pessoais, mas nenhum CPF de
   confiança alta"; "só CNPJ (dado de empresa)".
3. **Contadores por tipo:** total que **conta** por tipo (CPF, CNPJ, telefone, e-mail).
   Suspeitas não entram nesse total.
4. **Tabela por coluna:** as mesmas colunas de hoje. A confiança aparece colorida e as
   linhas de suspeita ficam atenuadas.

No rodapé:

- o **próximo passo** sugerido (`lgpd-scan anonymize <arquivo> --output <arquivo>_anon.csv`),
  só quando houver achado que conta;
- a nota sobre suspeitas, só quando houver suspeitas.

Esboço em terminal UTF-8 (num console cp1252, as bordas saem em ASCII):

```text
╭─ LGPD-Scan ───────────────────────────────────────────────────╮
│ demo.csv · 300 linhas                                         │
╰───────────────────────────────────────────────────────────────╯
╭─ RISCO ALTO ─────────╮ ╭ CPF ─╮ ╭ E-mail ╮ ╭ Telefone ╮ ╭ CNPJ ╮
│ CPF com confiança    │ │ 300  │ │  300   │ │   312    │ │ 300  │
│ alta                 │ ╰──────╯ ╰────────╯ ╰──────────╯ ╰──────╯
╰──────────────────────╯
 Coluna       Tipo      Contam  Suspeitas  % preench.  Confiança  Amostra
 cpf          CPF          300          0       100,0  alta       ***.483.378-**
 observacoes  Telefone      12          0         4,0  alta       (51) 9****-9791
 Próximo passo: lgpd-scan anonymize demo.csv --output demo_anon.csv
```

## Não metas

- Relatório HTML. Fica como issue da Fase 2.
- Interatividade (TUI, filtros, navegação).
- Qualquer mudança no JSON (`schema_version: 1`), no `anonymize`, nos códigos de saída
  (0, 1 e 2) ou nas opções da CLI. O formato continua se chamando `table`.

## Anti-metas: o painel fracassa se

- mostrar um **valor pessoal completo**. Amostras e nomes de coluna continuam passando por
  `nome_de_coluna_seguro` e pela máscara.
- **quebrar num console cp1252.** Medido em 2026-12-05: num console cp1252 o Rich troca as
  bordas por ASCII sozinho, mas um glifo fora do cp1252 (como `●`) vira `?`. Por isso o
  painel só usa caracteres que existem no cp1252 (`·` existe) e deixa as bordas a cargo do
  Rich.
- **depender só da cor.** O nível de risco e a confiança aparecem também em texto, porque a
  cor some em arquivo, em pipe e para quem não distingue cores.
- **gravar códigos ANSI no `--output`.** Continua valendo a regra da Task 10: o console de
  arquivo é fixo e sem cor, mesmo com `FORCE_COLOR`.
- ficar ilegível num terminal de 80 colunas. Os cartões quebram linha em vez de cortar.

## Caminhos considerados

| Caminho | Prós | Contras |
|---|---|---|
| **A. Painel com Rich no terminal (escolhido)** | Cabe na Fase 1 e não traz dependência nova (Rich 15 já está no lock). É o que aparece no GIF. | Não dá para compartilhar o painel. Para isso continua existindo o JSON. |
| B. Relatório HTML | Compartilhável. | Está fora do escopo da Fase 1 (design §1). Pede template e escape de conteúdo vindo do arquivo. Atrasa a publicação. |
| C. TUI com Textual | Interativo. | Dependência pesada para uma ferramenta que roda e termina. Ruim para CI e difícil de testar. |

O usuário deixou a escolha comigo ("a sua recomendação") e aprovou o caminho A com o esboço.

## Decisões do controlador (o usuário pode revisar)

- **Codificação e delimitador ficam fora do cabeçalho.** Hoje a `Analise` não traz esses dados.
  Mostrá-los exigiria mudar a `Analise` e, pela simetria, o JSON. Não vale para esta melhoria.
- **O `--output` no formato `table` grava o mesmo painel, sem cor.** Um só renderizador para
  tela e arquivo.
- **O caminho do arquivo no próximo passo aparece como o usuário digitou.** Ele já é exibido
  hoje e não é dado de terceiros.

## Para o builder

- O desenho fica em `report.py` (`renderizar_tabela` ou sucessora). O `cli.py` só muda se a
  assinatura mudar.
- Testes:
  - **conteúdo:** risco, motivo, contadores, próximo passo e nota de suspeita, cada um
    presente ou ausente no caso certo;
  - **privacidade:** nenhum valor completo, inclusive com CSV sem cabeçalho;
  - **cp1252:** sem `?` no lugar de glifo e sem traceback;
  - **arquivo:** `FORCE_COLOR` não grava ANSI no `--output`;
  - **largura:** 80 colunas sem corte de amostra;
  - **códigos de saída:** inalterados.
- Rodar a suíte em 3.11–3.14, com e sem `PYTHONUTF8=1`.
- ADR-0008 registrando a mudança da seção 5.5.
