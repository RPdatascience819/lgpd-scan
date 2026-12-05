# ADR-0009 — Nome do arquivo mascarado no JSON, sem mudar o `schema_version`

- **Status:** aceito
- **Data:** 2026-12-05

## Contexto

O painel do `scan` (ADR-0008) passou a mascarar o nome do arquivo com `nome_de_coluna_seguro`.
O JSON continuou gravando `analise.arquivo` sem máscara: com um arquivo `extrato_<CPF>.csv`,
o campo `arquivo` expunha o CPF completo (issue #41). Nenhuma saída da ferramenta pode conter
um valor pessoal completo (design da Fase 1, §1).

## Decisão

O campo `arquivo` do JSON passa por `nome_de_coluna_seguro`, como o painel e o campo
`coluna`. O `schema_version` continua em 1.

## Alternativas consideradas

| Alternativa | Prós | Contras | Por que não |
|---|---|---|---|
| Subir o `schema_version` para 2 | Sinaliza a mudança a quem consome o JSON | Ainda não há consumidor: nada foi publicado | O formato (chaves e tipos) não muda, só o conteúdo de um campo, e não há quem quebrar |
| Manter o nome sem máscara | Nenhuma mudança | Uma ferramenta de LGPD que vaza CPF no próprio relatório | Contradiz a proposta do produto |

## Consequências

- **Positivas:** o JSON e o painel aplicam a mesma máscara ao nome (o painel ainda troca
  caracteres não imprimíveis por `?`; o JSON os escapa); nenhuma saída do `scan` expõe um dado
  pessoal detectável no nome do arquivo.
- **Negativas / custos aceitos:** um nome legítimo com 9 ou mais dígitos seguidos (por exemplo,
  `pedido_123456789.csv`) também sai mascarado, o mesmo falso positivo já aceito para nomes de
  coluna. Dígitos de largura total continuam fora do alcance dos detectores (ADR-0008).
- **O que revisitar e quando:** depois da v0.1.0, qualquer mudança de conteúdo no JSON passa a
  exigir avaliação do `schema_version`, porque haverá consumidores.
