# `examples/`: dados sintéticos para demonstração

Única pasta onde arquivos de dados (`.csv`, `.xlsx`, `.parquet`, `.db`) podem
ser versionados; o `.gitignore` bloqueia esses formatos em qualquer outro lugar.

**Somente dados sintéticos**, gerados por código versionado no próprio projeto,
para que qualquer pessoa possa reproduzi-los e verificar que não há pessoa real.

## `clientes_ficticios.csv`

CSV de demonstração com 1.000 linhas de dados e cabeçalho, separador `;`,
codificação cp1252 e quebra de linha LF. Colunas:

| Coluna            | Conteúdo                                                           |
| ----------------- | ------------------------------------------------------------------ |
| `nome`            | Nome fictício (prenome + sobrenome, com acentos)                   |
| `cpf`             | CPF válido, em parte formatado e em parte só dígitos               |
| `email`           | E-mail fictício; dos domínios usados, só `example.com` é reservado |
| `contato`         | Telefone celular ou fixo, formatado ou não                         |
| `cnpj_empregador` | CNPJ formatado, metade alfanumérico                                |
| `codigo_pedido`   | Número de 11 dígitos aleatório: só deve render suspeitas           |
| `observacoes`     | Texto livre; poucas linhas trazem CPF, e-mail ou telefone solto    |

Para regenerar (a semente é fixa, então o arquivo sai idêntico):

```bash
uv run python examples/gerar_exemplos.py
```
