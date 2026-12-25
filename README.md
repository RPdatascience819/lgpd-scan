# LGPD-Scan

> Encontre dados pessoais brasileiros escondidos em arquivos CSV, avalie o risco e gere uma
> cópia com os dados mascarados, tudo pela linha de comando.

Planilhas exportadas circulam por e-mail e pastas compartilhadas com CPF e telefone em
colunas que ninguém lembra, às vezes no meio de um campo de observações. O LGPD-Scan ajuda
a descobrir onde esses dados estão, sem que o arquivo saia da sua máquina.

![Terminal: o scan acha CPFs com risco ALTO, o anonymize mascara 4.061 células e um novo scan da cópia dá risco NENHUM (restam só suspeitas, que não entram no risco)](https://raw.githubusercontent.com/RPdatascience819/lgpd-scan/main/docs/img/demo.svg)

> **Risco NENHUM não quer dizer "sem dados pessoais".** Nesta demonstração, as suspeitas que
> restam na cópia incluem 38 telefones soltos em texto livre, ainda legíveis. A opção
> `--incluir-suspeitas` mascara também as suspeitas, inclusive os alarmes falsos.

**Status:** v0.1.0, a primeira versão utilizável: arquivos CSV; CPF, CNPJ, e-mail e
telefone; comandos `scan` e `anonymize` (modo `mask`). Leia as [Limitações](#limitações)
antes de confiar no resultado.

## Instalação

Requer Python 3.11 ou mais novo.

```bash
uvx lgpd-scan scan planilha.csv     # roda sem instalar (uv)
pipx install lgpd-scan              # ou instala o comando lgpd-scan, isolado
```

Para testar sem usar um arquivo seu, baixe o
[`clientes_ficticios.csv`](https://github.com/RPdatascience819/lgpd-scan/blob/main/examples/clientes_ficticios.csv),
com 1.000 linhas de dados sintéticos, e rode na pasta em que ele ficou:

```bash
uvx lgpd-scan scan clientes_ficticios.csv
```

## Uso

### `scan`: o que tem no arquivo

```bash
lgpd-scan scan planilha.csv
lgpd-scan scan planilha.csv --format json --output relatorio.report.json
```

Mostra, por coluna, o tipo de dado encontrado, quantas ocorrências contam, a confiança e
uma amostra **já mascarada**: nenhuma saída da ferramenta mostra um valor completo. O
arquivo recebe um nível de risco:

| Risco | Quando |
|---|---|
| **ALTO** | algum CPF com confiança alta |
| **MÉDIO** | e-mail, telefone ou CPF que conta, mas nenhum CPF de confiança alta |
| **BAIXO** | só CNPJ (dado de empresa) |
| **NENHUM** | nada que conte |

**Confiança e suspeitas.** Só entram no relatório valores que passam na validação: dígito
verificador correto no CPF e no CNPJ, DDD existente no telefone. Entre eles, um valor formatado
(no padrão `000.000.000-00`), um e-mail ou um valor numa coluna cujo nome indica o tipo (`cpf`,
`telefone`) tem confiança alta e sempre conta.
Um número solto que *poderia* ser CPF ou telefone tem confiança média e só conta se o mesmo
tipo aparece em pelo menos metade das células preenchidas da coluna. Abaixo disso, ele
vira **suspeita**: aparece no relatório, mas não entra no risco. É o que evita que uma
coluna de códigos de pedido de 11 dígitos seja tratada como coluna de CPF. Detalhes no
[ADR-0007](https://github.com/RPdatascience819/lgpd-scan/blob/main/docs/adr/0007-confianca-e-risco.md).

Opções: `--format table|json`, `--output CAMINHO`, `--encoding ENC` e `--delimiter CHAR`
(codificação e delimitador são detectados quando omitidos).

### `anonymize`: uma cópia com os dados mascarados

```bash
lgpd-scan anonymize planilha.csv --output planilha_anon.csv
```

Mascara só o trecho que é dado pessoal e preserva o resto da célula, o delimitador, a
codificação e a quebra de linha. O arquivo de entrada **nunca** é alterado; sobrescrever uma
saída que já existe exige `--force`. Suspeitas não são mascaradas, a não ser com
`--incluir-suspeitas`. Para conferir, rode o `scan` na cópia.

### Códigos de saída

São um contrato público: não mudam sem uma versão nova.

| Comando | `0` | `1` | `2` |
|---|---|---|---|
| `scan` | nada que conte, **ou só CNPJ** | algum CPF, e-mail ou telefone que conta | erro de uso ou de leitura |
| `anonymize` | sucesso, mesmo sem nada a mascarar | — | erro de uso, leitura ou gravação |

É a semântica do `grep`: `lgpd-scan scan dados.csv` falha num pipeline de CI quando
encontra dado pessoal, sem flag extra.

## Privacidade da própria ferramenta

O LGPD-Scan roda só na sua máquina: não envia nada pela rede, não guarda cópia de nada e
nunca altera o arquivo original. Nenhuma saída (terminal, JSON, `--output`) mostra um valor
pessoal completo, só amostras mascaradas. Os caminhos de arquivo impressos nas mensagens
também passam pela máscara: uma pasta com 9 ou mais dígitos seguidos, ou com algo que
pareça CPF, CNPJ, e-mail ou telefone, aparece mascarada.

## Limitações

- **Só CSV.** Excel, Parquet e SQLite ficam para a Fase 2.
- **Só quatro tipos:** CPF, CNPJ, e-mail e telefone brasileiro. RG, CEP e placa ainda não
  são detectados.
- **Nem todo dado desses tipos é encontrado.** Os casos abaixo não são reconhecidos e, em
  geral, não aparecem no relatório e saem **sem máscara** na cópia:
  - CPF ou CNPJ com dígito verificador errado (por exemplo, com erro de digitação);
  - CPF que perdeu o zero à esquerda, comum em planilhas que o tratam como número;
  - telefone sem DDD, com `55` sem o `+` (`5511987654321`) ou com o 9 separado
    (`11 9 8765-4321`).
- **Só o modo `mask`.**
- **Suspeitas não contam.** Um CPF sem formatação, solto numa coluna em que é minoria, sai
  como suspeita: o risco não sobe e ele não é mascarado sem `--incluir-suspeitas`.
- **CNPJ alfanumérico:** aceito com letras maiúsculas `A–Z`. A Receita ainda não confirmou
  se exclui alguma letra ([ADR-0005](https://github.com/RPdatascience819/lgpd-scan/blob/main/docs/adr/0005-cnpj-alfanumerico.md)).
- **Dígitos de largura total** (`１２３`) e outras formas Unicode de dígito não são
  reconhecidos.
- **CSV em UTF-16 sem BOM** precisa de `--encoding utf-16-le` ou `utf-16-be`; sem isso, a
  leitura para com um erro que explica o que fazer.
- **Arquivos de vários GB** não foram otimizados.
- **A cópia do `anonymize` ainda é dado pessoal.** Só os quatro tipos acima são mascarados,
  e a máscara preserva parte dos dígitos; nomes, endereços e outras colunas ficam como
  estão. Pela LGPD (art. 5º, III, e art. 12), dado anonimizado é o que não permite
  identificar o titular por meios razoáveis, e esta cópia não atinge esse ponto sozinha.
  Trate-a com o mesmo cuidado do original.
- **Ferramenta de apoio, não de conformidade.** Ela ajuda a descobrir onde há dados
  pessoais e a reduzir a exposição. A conformidade com a LGPD depende de processos da
  organização (base legal, finalidade, segurança, direitos do titular), que nenhum
  software garante.

## O que vem na Fase 2

Planejado, sem data: leitura de Excel, Parquet e SQLite; detecção de RG, CEP e placa de
veículo; relatório em HTML; outros modos do `anonymize`: `hash`, `redact` e `drop`.

## Autor e contato

Criado por **Ronaldo Philippe**. Quer conversar sobre o projeto ou sobre os dados pessoais
nos arquivos da sua empresa? Fale comigo no
[LinkedIn](https://www.linkedin.com/in/ronaldo-philippe-b14381316/).

## Desenvolvimento

Pré-requisitos: [git](https://git-scm.com/) e
[uv](https://docs.astral.sh/uv/getting-started/installation/), que instala sozinho o Python
certo (3.14, fixado em `.python-version`). Versão mínima suportada: **3.11**.

```bash
git clone https://github.com/RPdatascience819/lgpd-scan.git
cd lgpd-scan
uv sync                             # cria .venv com as dependências do uv.lock
uv run pre-commit install           # ativa os hooks de commit e de mensagem
uv run python -m pytest             # a suíte de testes
uv run pre-commit run --all-files   # todos os hooks devem terminar em "Passed"
```

### Arquitetura

```text
cli.py ──► readers/csv_reader.py ──► detectors/{cpf,cnpj,email,telefone}.py ──► scoring.py
                                                                                   │
                                     report.py (terminal, JSON) ◄──────────────────┤
                                     anonymize.py (mask) ◄─────────────────────────┘
```

### Estrutura

```text
src/lgpd_scan/   código do pacote
tests/           testes com pytest
examples/        os ÚNICOS dados versionados, e só sintéticos (gerados por script)
docs/adr/        decisões de arquitetura
docs/img/        imagem da demonstração (gerada por examples/gerar_demo.py)
.github/         CI, Dependabot e template de PR
```

## Dados pessoais

Este é um projeto sobre LGPD num repositório público: **nenhum dado pessoal real**
entra aqui, nem "mascarado". Testes e exemplos usam só valores gerados por código.
Regras completas em [CONTRIBUTING](https://github.com/RPdatascience819/lgpd-scan/blob/main/CONTRIBUTING.md#dados-pessoais-regra-inegociável).

## Processo

- [CONTRIBUTING](https://github.com/RPdatascience819/lgpd-scan/blob/main/CONTRIBUTING.md): fluxo de branches, commits, DoR e DoD
- [Decisões de arquitetura (ADRs)](https://github.com/RPdatascience819/lgpd-scan/tree/main/docs/adr)
- [Contas e serviços](https://github.com/RPdatascience819/lgpd-scan/blob/main/docs/contas-e-servicos.md)
- [Board da Fase 1](https://github.com/RPdatascience819/lgpd-scan/milestone/2)

**Uso de IA:** desenvolvido com assistência de IA; decisões, revisão e testes são meus.

## Licença

MIT. Veja [LICENSE](https://github.com/RPdatascience819/lgpd-scan/blob/main/LICENSE).
