"""Gera ``docs/img/demo.svg``, a imagem do terminal que abre o README.

Roda a CLI de verdade (``lgpd_scan.cli.main``) três vezes sobre uma cópia de
``clientes_ficticios.csv`` numa pasta temporária: ``scan``, ``anonymize`` e
``scan`` na cópia anonimizada. A saída de cada comando é gravada por um console
do Rich e exportada como SVG.

Por que no mesmo processo, e não por subprocesso: num pipe do Windows o Rich
entra no modo "legacy windows" e não emite cor, e a quebra de linha vira CRLF;
o resultado dependeria da máquina. Aqui só a fábrica de console da CLI é
trocada por uma fixa (largura 100, truecolor, sem legacy), então o SVG sai byte
a byte igual em qualquer sistema com a mesma versão do Rich (ADR-0010).

Para regenerar::

    uv run python examples/gerar_demo.py
"""

import contextlib
import io
import re
import shutil
import tempfile
from pathlib import Path
from typing import TextIO

from rich.console import Console
from rich.text import Text

from lgpd_scan import cli

LARGURA = 100
RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "examples" / "clientes_ficticios.csv"
DESTINO = RAIZ / "docs" / "img" / "demo.svg"
COMANDOS = (
    ["scan", "clientes_ficticios.csv"],
    ["anonymize", "clientes_ficticios.csv", "--output", "clientes_ficticios_anon.csv"],
    ["scan", "clientes_ficticios_anon.csv"],
)


def _console(destino: TextIO, *, gravar: bool = False) -> Console:
    return Console(
        file=destino,
        record=gravar,
        force_terminal=True,
        legacy_windows=False,
        color_system="truecolor",
        width=LARGURA,
        highlight=False,
    )


def _rodar(argv: list[str]) -> tuple[str, int]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        codigo = cli.main(argv)
    return buffer.getvalue(), codigo


def main() -> None:
    cli.criar_console = _console  # a única peça trocada: cor fixa, sem depender do terminal
    gravador = _console(io.StringIO(), gravar=True)
    with tempfile.TemporaryDirectory() as pasta:
        shutil.copy(ORIGEM, Path(pasta) / ORIGEM.name)
        with contextlib.chdir(pasta):  # caminhos curtos na imagem, nada gravado no repositório
            for argv in COMANDOS:
                saida, codigo = _rodar(argv)
                gravador.print(Text("$ lgpd-scan " + " ".join(argv), style="bold green"))
                gravador.print(Text.from_ansi(saida), end="")
                gravador.print(Text(f"(código de saída {codigo})", style="dim"))
                gravador.print()
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    # O modelo do Rich deixa linhas só de indentação; o hook trailing-whitespace as reescreveria.
    # Os espaços visíveis do terminal saem como &#160;, então isto não muda a imagem.
    svg = re.sub(r"[ \t]+$", "", gravador.export_svg(title="lgpd-scan"), flags=re.MULTILINE)
    # `save_svg` grava em modo texto: no Windows sairia CRLF. `newline=""` mantém LF em todo SO.
    DESTINO.write_text(svg, encoding="utf-8", newline="")
    print(f"Gravado: {DESTINO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
