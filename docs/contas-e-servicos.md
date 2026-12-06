# Contas e serviços

Inventário **sem nenhum segredo**: aqui não entram senhas, tokens, chaves,
códigos de recuperação nem e-mails de login. Credenciais ficam no gerenciador
de senhas do responsável; chaves de API são geradas só na fase que as usa.

| Serviço | Para que serve | Fase que usa | Conta criada | 2FA | Plano |
|---|---|---|---|---|---|
| GitHub | Código, PRs, CI (Actions), Dependabot, ruleset da `main` | Fase 0 em diante | sim | sim | Free |
| PyPI | Publicar o pacote `lgpd-scan` | Fase 1 (Task 13) | não | obrigatório pelo PyPI | Gratuito |
| TestPyPI | Ensaiar a publicação sem afetar o PyPI real | Fase 1 (Task 13) | não | obrigatório pelo PyPI | Gratuito |

## Publicação sem token (Trusted Publishing)

O pacote é publicado pelo workflow `.github/workflows/publicar.yml` via **Trusted
Publishing** (OIDC): o PyPI confia num workflow específico deste repositório e não existe
token de API para guardar ou vazar. Uma tag `v*` dispara o workflow; com `rc` no nome
publica no TestPyPI (ensaio), sem `rc` publica no PyPI depois da aprovação manual no
environment `pypi`.

Valores do *pending publisher*, iguais nas duas contas exceto o environment:

| Campo no PyPI | TestPyPI | PyPI |
|---|---|---|
| PyPI Project Name | `lgpd-scan` | `lgpd-scan` |
| Owner | `RPdatascience819` | `RPdatascience819` |
| Repository name | `lgpd-scan` | `lgpd-scan` |
| Workflow name | `publicar.yml` | `publicar.yml` |
| Environment name | `testpypi` | `pypi` |

No GitHub (Settings → Environments): `testpypi` sem restrição; `pypi` com *required
reviewer* = o mantenedor, para que nenhuma versão chegue ao PyPI sem aprovação.

## Regras

- 2FA ativo em toda conta que tenha acesso de escrita ao projeto.
- Códigos de recuperação no gerenciador de senhas, nunca no repositório nem em
  nota solta.
- Nenhum segredo é colado em chat, issue, PR ou log de CI.
- Token só quando não houver alternativa sem token, com o menor escopo e a
  menor validade possíveis.
