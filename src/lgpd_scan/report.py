"""Relatório do `scan`: tabela no terminal (Rich) e JSON estável (design 5.5).

Nada aqui vê o valor original de uma célula: a `amostra` de `LinhaRelatorio` já nasce
mascarada em `scoring`, e este módulo só a repassa.
"""

import io
import json
import ntpath
import os
import re
from typing import TextIO

from rich import box
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from lgpd_scan.detectors import DETECTORES
from lgpd_scan.detectors.base import Ocorrencia, Tipo
from lgpd_scan.mascara import mascarar
from lgpd_scan.scoring import Analise, Confianca, LinhaRelatorio, Risco

SCHEMA_VERSION = 1

_DIGITOS_LONGOS = re.compile(r"[0-9]{9,}")  # só dígitos ASCII, não os de outros alfabetos

# Largura usada quando o destino não é um terminal (arquivo ou pipe): sem ela o Rich assume 80
# colunas e a amostra mascarada de um e-mail longo seria dobrada de forma ilegível.
LARGURA_FORA_DO_TERMINAL = 200

# Marca curta das linhas ambíguas (conflito CPF x telefone resolvido sem contexto), acrescentada
# à confiança. Ao lado da amostra ficaria longe do que ela qualifica: a confiança é a coluna que
# diz "quanto confiar" nesta linha.
MARCA_AMBIGUO = "(amb.)"
MARCA_SUSPEITA = "(suspeita)"

NOTA_SUSPEITAS = (
    "Suspeitas não entram no risco. Use --incluir-suspeitas no anonymize para mascará-las."
)
SEM_ACHADOS = "Nenhum dado pessoal encontrado."

_NOME_TIPO = {
    Tipo.CPF: "CPF",
    Tipo.CNPJ: "CNPJ",
    Tipo.EMAIL: "E-mail",
    Tipo.TELEFONE: "Telefone",
}
_NOME_CONFIANCA = {Confianca.ALTA: "alta", Confianca.MEDIA: "média"}
_ESTILO_CONFIANCA = {Confianca.ALTA: "green", Confianca.MEDIA: "yellow"}

# Motivo de cada nível, derivado das regras do ADR-0007. Só caracteres do cp1252.
MOTIVO_RISCO = {
    Risco.ALTO: "CPF com confiança alta",
    Risco.MEDIO: "dados pessoais, mas nenhum CPF de confiança alta",
    Risco.BAIXO: "só CNPJ (dado de empresa)",
    Risco.NENHUM: "nada que conte no risco",
}
ESTILO_RISCO = {
    Risco.ALTO: "bold red",
    Risco.MEDIO: "bold yellow",
    Risco.BAIXO: "bold blue",
    Risco.NENHUM: "bold green",
}
PROXIMO_PASSO = "Próximo passo: "
PROXIMO_PASSO_GENERICO = f"{PROXIMO_PASSO}lgpd-scan anonymize ARQUIVO --output SAIDA"


def criar_console(destino: TextIO) -> Console:
    """Console para o stdout; fora de um terminal, largo o bastante para não dobrar a amostra."""
    console = Console(file=destino, highlight=False)
    if console.is_terminal:
        return console
    return Console(
        file=destino, highlight=False, force_terminal=False, width=LARGURA_FORA_DO_TERMINAL
    )


def criar_console_de_arquivo(destino: TextIO) -> Console:
    """Console para `--output`: nunca consulta o terminal nem o ambiente.

    `FORCE_COLOR` e `COLUMNS` não valem aqui: o arquivo é sempre sem cor e com largura fixa.
    """
    return Console(
        file=destino,
        highlight=False,
        force_terminal=False,
        no_color=True,
        legacy_windows=False,  # o arquivo não pode depender do console onde o comando rodou
        width=LARGURA_FORA_DO_TERMINAL,
    )


def tabela_como_texto(analise: Analise, *, caminho: str | None = None) -> str:
    """O painel inteiro numa string, no formato de `--output`."""
    buffer = io.StringIO()
    renderizar_tabela(analise, criar_console_de_arquivo(buffer), caminho=caminho)
    return buffer.getvalue()


def _agrupar(ocorrencias: list[Ocorrencia]) -> list[list[Ocorrencia]]:
    """Junta as ocorrências que se sobrepõem, em ordem de posição."""
    grupos: list[list[Ocorrencia]] = []
    fim = -1
    for o in sorted(ocorrencias, key=lambda o: (o.inicio, o.fim)):
        if grupos and o.inicio < fim:
            grupos[-1].append(o)
            fim = max(fim, o.fim)
        else:
            grupos.append([o])
            fim = o.fim
    return grupos


def nome_de_coluna_seguro(nome: str) -> str:
    """O nome da coluna com todo dado pessoal detectado mascarado.

    Um CSV sem cabeçalho faz a primeira linha de dados virar "cabeçalho"; sem isto, o relatório
    imprimiria um CPF ou e-mail inteiro no campo `coluna`.

    Defesa em profundidade: dados colados um no outro ("<CPF><CPF>") escapam das fronteiras dos
    detectores. Por isso, depois da máscara, toda sequência de 9 ou mais dígitos ASCII que
    restar vira `*`, com o mesmo comprimento. Falso positivo aceito: um nome legítimo como
    "pedido_11144477735" é mascarado e gera o aviso de cabeçalho.
    """
    grupos = _agrupar([o for detectar in DETECTORES for o in detectar(nome)])
    for grupo in reversed(grupos):  # da direita para a esquerda: os índices não se deslocam
        inicio = min(o.inicio for o in grupo)
        fim = max(o.fim for o in grupo)
        maior = max(grupo, key=lambda o: o.fim - o.inicio)
        antes = "".join("*" if c.isalnum() else c for c in nome[inicio : maior.inicio])
        meio = mascarar(nome[maior.inicio : maior.fim], maior.tipo)
        depois = "".join("*" if c.isalnum() else c for c in nome[maior.fim : fim])
        nome = nome[:inicio] + antes + meio + depois + nome[fim:]
    return _DIGITOS_LONGOS.sub(lambda m: "*" * len(m.group()), nome)


def caminho_seguro(caminho: str | os.PathLike[str]) -> str:
    """O caminho pronto para uma mensagem: dado pessoal mascarado e só caracteres imprimíveis.

    Mascara o caminho inteiro, pastas também: "extrato_<CPF>/x.csv" vaza tanto quanto
    "extrato_<CPF>.csv". Controle (ESC, quebra de linha) vira `?`, para o nome não mexer no
    terminal.
    """
    return "".join(c if c.isprintable() else "?" for c in nome_de_coluna_seguro(str(caminho)))


def _milhar(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _percentual(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def renderizar_json(analise: Analise) -> str:
    """O relatório em JSON, ASCII puro (`\\uXXXX` para o resto), chaves na ordem do esquema v1."""
    documento = {
        "schema_version": SCHEMA_VERSION,
        # O nome do arquivo pode conter dado pessoal ("extrato_<CPF>.csv"): mesma máscara do
        # painel e dos nomes de coluna (ADR-0009).
        "arquivo": nome_de_coluna_seguro(analise.arquivo),
        "linhas": analise.linhas,
        "risco": analise.risco.value,
        "colunas": [
            {
                "coluna": nome_de_coluna_seguro(c.coluna),
                "indice_coluna": c.indice_coluna,
                "tipo": c.tipo.value,
                "contam": c.contam,
                "suspeitas": c.suspeitas,
                "pct_preenchidas": round(c.pct_preenchidas, 1),
                "confianca": c.confianca.value,
                "amostra": c.amostra,
                "ambiguo": c.ambiguo,
            }
            for c in analise.colunas
        ],
    }
    return json.dumps(documento, ensure_ascii=True, indent=2)


def _so_suspeita(linha: LinhaRelatorio) -> bool:
    return linha.contam == 0 and linha.suspeitas > 0


def _com_aspas_se_preciso(caminho: str) -> str:
    # Aspas duplas também com `\`: no bash, `C:\dados` sem aspas perde as barras. Seguro nos
    # três shells porque `$`, crase, `"` e `%` já estão fora do conjunto aceito.
    return f'"{caminho}"' if " " in caminho or "\\" in caminho else caminho


_SEGURO_NO_CAMINHO = frozenset(" _.-/\\")


def _caminho_copiavel(caminho: str, encoding: str | None) -> bool:
    """Verdadeiro se o caminho pode ir num comando que o usuário copia sem surpresa.

    Só letras e dígitos ASCII e ` _.-/\\`, mais `:` na letra de unidade (`C:`): fora disso
    (`&`, `(`, `'`, `$`, `"`, `%`, controle, dígitos de largura total) o comando quebraria no
    shell ou escaparia dos detectores. Também recusa nome que comece com `-` (viraria opção),
    que contenha dado pessoal e o que o console não consegue escrever.
    """
    if not caminho or caminho.startswith("-"):
        return False
    for i, c in enumerate(caminho):
        if c == ":":
            if i != 1 or not (caminho[0].isascii() and caminho[0].isalpha()):
                return False
        elif not ((c.isascii() and c.isalnum()) or c in _SEGURO_NO_CAMINHO):
            return False
    if nome_de_coluna_seguro(caminho) != caminho:
        return False
    if encoding is not None:
        try:
            caminho.encode(encoding)
        except UnicodeEncodeError:
            return False
    return True


def _proximo_passo(caminho: str, encoding: str | None) -> str:
    """O comando `anonymize` sugerido, com a saída `<nome>_anon<ext>`."""
    if not _caminho_copiavel(caminho, encoding):
        return PROXIMO_PASSO_GENERICO
    raiz, extensao = ntpath.splitext(caminho)  # `/` e `\` separam em qualquer SO
    saida = f"{raiz}_anon{extensao}"
    return (
        f"{PROXIMO_PASSO}lgpd-scan anonymize {_com_aspas_se_preciso(caminho)} "
        f"--output {_com_aspas_se_preciso(saida)}"
    )


def _contadores(analise: Analise) -> list[Panel]:
    """Um cartão por tipo com total que conta (suspeitas ficam de fora)."""
    cartoes = []
    for tipo, nome in _NOME_TIPO.items():
        total = sum(linha.contam for linha in analise.colunas if linha.tipo == tipo)
        if total > 0:
            cartoes.append(Panel(Text(_milhar(total)), title=Text(nome), expand=False))
    return cartoes


def renderizar_tabela(analise: Analise, console: Console, *, caminho: str | None = None) -> None:
    """Imprime o painel: cabeçalho, risco, contadores, tabela, nota e próximo passo."""
    # `Text` em toda célula, título e corpo: nome de arquivo e de coluna vêm de fora e não
    # podem ser interpretados como markup do Rich (`[bold]`) nem como emoji (`:smile:`).
    unidade = "linha" if analise.linhas == 1 else "linhas"
    arquivo = caminho_seguro(analise.arquivo)
    corpo = f"{arquivo} · {_milhar(analise.linhas)} {unidade}"
    console.print(Panel(Text(corpo), title="LGPD-Scan", expand=False))
    risco = analise.risco
    cartao_de_risco = Panel(
        Text(MOTIVO_RISCO[risco]),
        title=Text(f"risco {risco.value.upper()}"),
        border_style=ESTILO_RISCO[risco],
        expand=False,
    )
    console.print(Columns([cartao_de_risco, *_contadores(analise)]))
    if not analise.colunas:
        console.print(Text(SEM_ACHADOS))
        return

    # collapse_padding: sem ele a tabela de 7 colunas passa de 80 colunas e dobra a amostra.
    tabela = Table(box=box.SIMPLE_HEAD, pad_edge=False, collapse_padding=True, show_edge=False)
    # overflow="fold" em todas: dobra a linha em vez de cortar com reticências, mesmo no
    # cabeçalho, para nunca esconder parte de um nome de coluna ou da amostra.
    tabela.add_column("Coluna", overflow="fold")
    tabela.add_column("Tipo", overflow="fold")
    tabela.add_column("Contam", justify="right", overflow="fold")
    tabela.add_column("Suspeitas", justify="right", overflow="fold")
    tabela.add_column("% preench.", justify="right", overflow="fold")
    tabela.add_column("Confiança", overflow="fold")
    tabela.add_column("Amostra", overflow="fold")
    for linha in analise.colunas:
        confianca = _NOME_CONFIANCA[linha.confianca]
        if linha.ambiguo:
            confianca = f"{confianca} {MARCA_AMBIGUO}"
        amostra = linha.amostra
        if _so_suspeita(linha):
            amostra = f"{amostra}  {MARCA_SUSPEITA}"
        tabela.add_row(
            Text(nome_de_coluna_seguro(linha.coluna)),
            Text(_NOME_TIPO[linha.tipo]),
            Text(_milhar(linha.contam)),
            Text(_milhar(linha.suspeitas)),
            Text(_percentual(linha.pct_preenchidas)),
            Text(confianca, style=_ESTILO_CONFIANCA[linha.confianca]),
            Text(amostra),
            style="dim" if _so_suspeita(linha) else None,
        )
    console.print(tabela)
    if any(linha.suspeitas > 0 for linha in analise.colunas):
        console.print(Text(NOTA_SUSPEITAS))
    if caminho is not None and any(linha.contam > 0 for linha in analise.colunas):
        # soft_wrap: sem "\n" real, para quem copia o comando não colar duas linhas.
        console.print(Text(_proximo_passo(caminho, console.encoding)), soft_wrap=True)
