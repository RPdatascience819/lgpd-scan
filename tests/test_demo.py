"""A imagem do README nunca pode mostrar um valor completo do CSV de exemplo."""

import csv
import html
import re
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SVG = RAIZ / "docs" / "img" / "demo.svg"
CSV = RAIZ / "examples" / "clientes_ficticios.csv"
TEXTO_SVG = re.compile(r'<text class="[^"]*-r\d+"(?P<atributos>[^>]*)>(?P<texto>.*?)</text>', re.S)


def _linhas_do_svg() -> list[str]:
    """Remonta o texto do terminal: o Rich parte cada linha em vários <text>, um por estilo."""
    linhas: dict[float, list[tuple[float, str]]] = defaultdict(list)
    for m in TEXTO_SVG.finditer(SVG.read_text(encoding="utf-8")):
        atributos = m.group("atributos")
        x = float(re.search(r'x="([\d.]+)"', atributos).group(1))  # type: ignore[union-attr]
        y = float(re.search(r'y="([\d.]+)"', atributos).group(1))  # type: ignore[union-attr]
        linhas[y].append((x, html.unescape(m.group("texto")).replace("\xa0", " ")))
    return ["".join(t for _, t in sorted(partes)) for _, partes in sorted(linhas.items())]


def _valores_do_csv() -> set[str]:
    with CSV.open(encoding="cp1252", newline="") as arquivo:
        dados = list(csv.reader(arquivo, delimiter=";"))[1:]
    return {valor for linha in dados for valor in linha if len(valor) >= 6}


def test_demo_mostra_a_sequencia_completa() -> None:
    texto = "\n".join(_linhas_do_svg())
    for esperado in ("risco ALTO", "Anonimização concluída", "risco NENHUM", "***998698**"):
        assert esperado in texto  # controle: o extrator lê o SVG de verdade


def test_demo_nao_mostra_nenhum_valor_completo() -> None:
    linhas = _linhas_do_svg()
    texto = "\n".join(linhas)
    valores = _valores_do_csv()
    assert [v for v in valores if v in texto] == []
    digitos_por_linha = [re.sub(r"\D", "", linha) for linha in linhas]
    sequencias = {re.sub(r"\D", "", v) for v in valores} - {""}
    sequencias = {s for s in sequencias if len(s) >= 8}
    assert [s for s in sequencias if any(s in d for d in digitos_por_linha)] == []
