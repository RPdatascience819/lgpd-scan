# ADR-0011 — Travas da publicação: só a `main`, testes antes do build e canal pela versão

- **Status:** aceito
- **Data:** 2026-12-13

## Contexto

O `publicar.yml` da Task 13 (Passo 1) publicava qualquer commit que recebesse uma tag `v*`,
sem rodar testes, e escolhia o destino procurando o texto `rc` no nome da tag. A revisão de
2026-12-13 (revisor de código e segurança) apontou três consequências:

- uma tag num commit de branch, nunca revisado nem testado, seria publicada; no TestPyPI sem
  barreira nenhuma, e no PyPI só com a aprovação manual, que não mostra o estado do CI;
- tags `a1`, `b1`, `.dev1` e `.post1` iriam para o PyPI real;
- o ensaio previsto no plano (`uvx --index <TestPyPI> --index-strategy unsafe-best-match`)
  deixaria qualquer dependência ser resolvida no TestPyPI, onde qualquer pessoa publica
  qualquer nome. A documentação do uv chama a estratégia padrão de proteção contra
  *dependency confusion*; `unsafe-best-match` desliga essa proteção.

## Decisão

1. O job `build` faz checkout com o histórico completo e falha se o commit da tag não for
   ancestral de `origin/main`. Consequência de processo: a tag é criada na `main`, depois do
   merge.
2. O job `build` roda `uv sync --locked` e `uv run pytest` antes do `uv build`.
3. O canal sai da versão do `pyproject.toml` (já igual à tag): `X.Y.Z` → PyPI,
   `X.Y.ZrcN` → TestPyPI, qualquer outra forma falha. Os jobs de publicação leem esse
   resultado (`needs.build.outputs.canal`), não o nome da tag.
4. O teste de fumaça, além do `--version`, roda `scan` no CSV de exemplo com Python 3.11 (a
   versão mínima) e exige o código 1 (risco encontrado).
5. O ensaio do TestPyPI baixa **só a wheel** do `lgpd-scan`
   (`pip download --no-deps --only-binary :all:`, que nunca constrói um sdist), confere o
   SHA-256 com o do artefato do workflow e roda `uvx --from <wheel>`, com as dependências
   vindas só do PyPI.
6. Os environments aceitam só tags `v*`, e um ruleset de tags impede criar, mover ou apagar
   `v*` sem o papel de administrador; só ele pode mover uma tag publicada
   (`docs/contas-e-servicos.md`).

## Alternativas consideradas

| Alternativa | Prós | Contras | Por que não |
|---|---|---|---|
| Confiar só na aprovação manual do environment `pypi` | Nada a mudar | Não cobre o TestPyPI; quem aprova não vê o CI do commit | A trava tem de estar no próprio workflow |
| Exigir o status do CI do commit pela API | Não repete os testes | Mais código, permissão extra de leitura de checks | Rodar o `pytest` no build é mais simples e prova o artefato construído |
| `packaging.version.Version(...).is_prerelease` | Cobre toda a PEP 440 | Precisa instalar `packaging` no passo; `a`/`b`/`.dev` continuariam aceitos | Só publicamos duas formas; uma expressão regular estrita rejeita o resto |
| Ensaiar com `--index-strategy first-index` | Comando de uma linha | O índice do TestPyPI viria antes do PyPI, e um `rich` publicado lá por terceiros ainda seria escolhido | Só a wheel baixada, com hash conferido, isola a origem |

## Consequências

- **Positivas:** só código mesclado e testado chega a um índice; uma tag fora do padrão falha
  antes de publicar; o ensaio não executa código de terceiros vindo do TestPyPI.
- **Negativas / custos aceitos:** o build de release demora mais (testes e um Python 3.11 no
  teste de fumaça); a versão final `X.Y.Z` continua sem ensaio próprio no TestPyPI, porque o
  ensaio é sempre de um `rc`.
