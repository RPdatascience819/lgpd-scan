# Painel do `scan` — plano de implementação

> **Para agentes:** use superpowers:subagent-driven-development (recomendado) ou
> superpowers:executing-plans. Os passos usam caixas (`- [ ]`) para acompanhamento.

**Objetivo:** o formato `table` do `scan` passa a imprimir um painel com cabeçalho, cartão de
risco, contadores por tipo, a tabela por coluna e o próximo passo.

**Arquitetura:** a mudança fica em `report.py`, que continua com um só renderizador para tela e
`--output`. O `cli.py` só passa adiante o caminho digitado, usado no próximo passo. A
`Analise`, o JSON e os códigos de saída não mudam.

**Tecnologia:** Python 3.11–3.15 e Rich 15 (`Panel`, `Columns`, `Table` e `Text`), sem
dependência nova.

**Design:** [docs/design/2026-12-05-painel-do-scan-design.md](../design/2026-12-05-painel-do-scan-design.md)

## Restrições globais

- Nenhum valor pessoal completo na saída. Nomes de coluna passam por `nome_de_coluna_seguro`;
  amostras já chegam mascaradas.
- Todo texto que vem do arquivo ou da linha de comando entra como `Text(...)`, nunca como
  markup do Rich.
- Só caracteres que existem no cp1252 em texto escrito por nós. As bordas ficam com o Rich,
  que já troca para ASCII num console cp1252 (medido em 2026-12-05).
- O nível de risco e a confiança aparecem também em texto, não só em cor.
- O `--output` nunca grava ANSI (`criar_console_de_arquivo` continua igual).
- O JSON (`schema_version: 1`), as opções da CLI e os códigos de saída 0, 1 e 2 não mudam.
- Nenhum teste altera `os.name`. Testes de subprocesso decodificam com codificação explícita.

## Foco da revisão

1. Nome de arquivo ou caminho com `[bold]` ou `:smile:` deve sair literal, sem markup nem emoji.
2. Arquivo sem nenhuma ocorrência deve mostrar o cartão NENHUM e `SEM_ACHADOS`, sem
   contadores nem próximo passo.
3. Arquivo só com suspeitas deve mostrar NENHUM, a nota de suspeitas, nenhum contador e
   nenhum próximo passo.
4. Caminho com espaço deve aparecer entre aspas duplas no próximo passo, para o comando
   funcionar se copiado.
5. CSV sem cabeçalho, com CPF no nome da coluna, deve continuar mascarado no painel. Os
   testes da Task 10 cobrem; eles precisam continuar passando sem alteração.

---

### Task 1: painel no `report.py`, ligação no `cli.py` e ADR-0008

**Arquivos:**
- Modificar: `src/lgpd_scan/report.py` (`renderizar_tabela`, `tabela_como_texto`)
- Modificar: `src/lgpd_scan/cli.py` (`_escrever_no_stdout` e o ramo `--output` do `scan`)
- Testes: `tests/test_report.py`, `tests/test_cli_scan.py`
- Criar: `docs/adr/0008-painel-do-scan.md` (seguir `docs/adr/0000-template.md`)

**Interfaces:**
- `renderizar_tabela(analise: Analise, console: Console, *, caminho: str | None = None) -> None`
- `tabela_como_texto(analise: Analise, *, caminho: str | None = None) -> str`
- Constantes públicas novas em `report.py`, com texto exato:
  - `MOTIVO_RISCO: dict[Risco, str]`:
    - `ALTO`: `"CPF com confiança alta"`
    - `MEDIO`: `"dados pessoais, mas nenhum CPF de confiança alta"`
    - `BAIXO`: `"só CNPJ (dado de empresa)"`
    - `NENHUM`: `"nada que conte no risco"`
  - `ESTILO_RISCO: dict[Risco, str]`:
    - `ALTO`: `"bold red"`
    - `MEDIO`: `"bold yellow"`
    - `BAIXO`: `"bold blue"`
    - `NENHUM`: `"bold green"`
  - `PROXIMO_PASSO = "Próximo passo: "`

**Layout, em ordem:**
1. `Panel` com título `"LGPD-Scan"` e corpo `"{arquivo} · {linhas com _milhar} linhas"`.
2. `Columns` com:
   - o cartão de risco: `Panel` de título `"risco {NÍVEL}"`, onde NÍVEL é
     `risco.value.upper()`; corpo com o motivo; borda no `ESTILO_RISCO`. O título mantém o
     literal `risco ALTO`, que os testes atuais procuram;
   - um `Panel` pequeno por tipo com total que conta maior que zero, na ordem de `_NOME_TIPO`
     (CPF, CNPJ, E-mail, Telefone), com título = nome do tipo e corpo = soma de `contam`.
3. Sem colunas: `SEM_ACHADOS`. Com colunas: a tabela atual, com a confiança colorida (`alta`
   em `"green"`, `média` em `"yellow"`) e as linhas só de suspeita em `style="dim"`.
4. `NOTA_SUSPEITAS`, quando houver suspeita (como hoje).
5. Quando `caminho` é dado e algum `contam > 0`:
   `PROXIMO_PASSO + "lgpd-scan anonymize {c} --output {s}"`.
   - `s` é `caminho` com `_anon` antes da extensão (`dados.csv` vira `dados_anon.csv`).
   - `c` e `s` vão entre aspas duplas se contiverem espaço.

- [ ] **Passo 1: escrever os testes que falham, em `tests/test_report.py`**
  (use os helpers `_analise`, `_linha` e `_tabela`; acrescente `caminho` ao `_tabela`)
  - `test_painel_mostra_cabecalho_risco_e_motivo`: saída de ALTO contém `"LGPD-Scan"`,
    `"clientes.csv · 1.000 linhas"`, `"risco ALTO"` e `MOTIVO_RISCO[Risco.ALTO]`.
  - `test_motivo_de_cada_nivel` (parametrizado nos 4 níveis): o motivo exato aparece.
  - `test_contadores_somam_so_o_que_conta`: duas linhas CPF (contam 10 e 5, suspeitas 7)
    produzem um cartão `CPF` com `15`. Nenhum `22` aparece, e não há cartão de tipo ausente.
  - `test_sem_achados_sem_contadores_nem_proximo_passo`: `SEM_ACHADOS` presente;
    `PROXIMO_PASSO` ausente.
  - `test_so_suspeitas_tem_nota_e_nao_tem_proximo_passo`: `NOTA_SUSPEITAS` presente;
    `PROXIMO_PASSO` ausente; `risco NENHUM` presente.
  - `test_proximo_passo_sugere_a_saida_anon`: com `caminho="dados.csv"`, aparece
    `"lgpd-scan anonymize dados.csv --output dados_anon.csv"`.
  - `test_proximo_passo_com_espaco_usa_aspas`: com `caminho="meus dados.csv"`, aparece
    `'"meus dados.csv" --output "meus dados_anon.csv"'`.
  - `test_markup_no_nome_do_arquivo_sai_literal`: com `arquivo="[bold]x:smile:.csv"`, a saída
    contém o texto literal e não contém o emoji.
  - `test_painel_em_cp1252_estrito`: renderiza num
    `io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")` com
    `force_terminal=False` e `width=80`. Não pode levantar exceção, e os bytes decodificados
    não contêm `?`.
  - `test_80_colunas_nao_corta_amostra`: com `width=80`, a amostra
    `"c*******@example.com"` aparece inteira numa linha e não há `…`.
  - `test_arquivo_nunca_tem_ansi`: `tabela_como_texto(..., caminho="a.csv")` com
    `FORCE_COLOR=1` no ambiente (monkeypatch) não contém `"\x1b"`.
- [ ] **Passo 2: rodar e ver falhar.**
  `uv run python -m pytest tests/test_report.py -q -p no:cacheprovider`
  Esperado: os testes novos falham (nomes ou textos ausentes).
- [ ] **Passo 3: implementar o layout acima em `report.py`.**
- [ ] **Passo 4: no `cli.py`, passar `caminho=str(args.arquivo)` para `renderizar_tabela` e
  `tabela_como_texto`.**
  Acrescentar em `tests/test_cli_scan.py` o teste `test_scan_mostra_proximo_passo` (CSV
  sintético com CPF, código 1, `PROXIMO_PASSO` no stdout).
- [ ] **Passo 5: atualizar só os testes que conferem o título antigo.**
  São `tests/test_report.py:97` e `tests/test_cli_scan.py:148`. A primeira linha deixa de
  ser `LGPD-Scan · … · risco X`; passam a conferir o cabeçalho e o `risco X` em separado.
  Nenhum outro teste existente pode ser alterado.
- [ ] **Passo 6: suíte completa.**
  `uv run python -m pytest -q -p no:cacheprovider`, também com `PYTHONUTF8=1`; depois
  `uv run python -m mypy` e `uv run pre-commit run --all-files`. Tudo verde.
- [ ] **Passo 7: escrever `docs/adr/0008-painel-do-scan.md`** (Status: aceito; Data:
  2026-12-05).
  - Contexto: tabela crua e vitrine.
  - Decisão: painel Rich no formato `table`.
  - Alternativas: HTML (Fase 2) e Textual.
  - Consequências: a primeira linha da saída mudou (o JSON é o contrato estável); só cp1252.
- [ ] **Passo 8: dois commits.**
  - `feat(report): mostra o resultado do scan em painel no terminal`
  - `docs(adr): registra o painel do scan (ADR-0008)`
