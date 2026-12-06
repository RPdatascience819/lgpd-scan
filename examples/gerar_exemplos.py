"""Gera ``clientes_ficticios.csv``, o CSV de demonstração do LGPD-Scan.

Todos os dados são 100% sintéticos: CPFs, CNPJs, telefones e e-mails vêm de
``lgpd_scan._sinteticos`` (dígitos verificadores válidos, domínios reservados
para exemplo) e os nomes são sorteados de duas listas curtas. Nenhuma pessoa
real aparece aqui.

A semente é fixa (``random.Random(2026)``), então rodar o script de novo gera
exatamente os mesmos bytes. O arquivo sai em cp1252, separador ``;`` e quebra
de linha LF (o repositório força LF).

Para regenerar::

    uv run python examples/gerar_exemplos.py
"""

import csv
import random
from pathlib import Path

from lgpd_scan._sinteticos import gerar_cnpj, gerar_cpf, gerar_email, gerar_telefone

SEMENTE = 2026
LINHAS = 1000
DESTINO = Path(__file__).parent / "clientes_ficticios.csv"

CABECALHO = (
    "nome",
    "cpf",
    "email",
    "contato",
    "cnpj_empregador",
    "codigo_pedido",
    "observacoes",
)

PRENOMES = ("João", "Maria", "José", "Ana", "Conceição", "Lúcia", "Pedro", "Beatriz")
SOBRENOMES = ("Silva", "Souza", "Oliveira", "Santos", "Antunes", "Fernandes", "Araújo", "Lima")

OBSERVACOES = (
    "Cliente prefere atendimento por chat",
    "Entrega agendada para o período da tarde",
    "Pedido sem pendências",
    "Solicitou segunda via da nota",
    "Retornar contato na próxima semana",
    "Cadastro atualizado no balcão",
    "Pagamento confirmado",
    "Sem observações",
)


def _observacao(rng: random.Random) -> str:
    """Frase fixa na maioria das linhas; em ~10% embute um dado pessoal."""
    sorteio = rng.random()
    if sorteio < 0.04:
        return f"Conferir cadastro do titular {gerar_cpf(rng, formatado=True)}"
    if sorteio < 0.07:
        return f"Enviar comprovante para {gerar_email(rng)}"
    if sorteio < 0.10:
        return f"Ligar para o número {gerar_telefone(rng, celular=True, formatado=False)}"
    return rng.choice(OBSERVACOES)


def _linha(rng: random.Random, indice: int) -> list[str]:
    nome = f"{rng.choice(PRENOMES)} {rng.choice(SOBRENOMES)}"
    cpf = gerar_cpf(rng, formatado=rng.random() < 0.5)
    email = gerar_email(rng)
    contato = gerar_telefone(rng, celular=rng.random() < 0.6, formatado=rng.random() < 0.5)
    cnpj = gerar_cnpj(rng, alfanumerico=indice % 2 == 0, formatado=True)
    pedido = "".join(rng.choice("0123456789") for _ in range(11))
    return [nome, cpf, email, contato, cnpj, pedido, _observacao(rng)]


def main() -> None:
    rng = random.Random(SEMENTE)
    with open(DESTINO, "w", encoding="cp1252", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";", lineterminator="\n")
        escritor.writerow(CABECALHO)
        for indice in range(LINHAS):
            escritor.writerow(_linha(rng, indice))


if __name__ == "__main__":
    main()
