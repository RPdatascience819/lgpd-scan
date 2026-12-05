"""Testes do relatório (tabela Rich e JSON). Dados só sintéticos."""

import io
import json
import random

import pytest
from rich.console import Console

from lgpd_scan._sinteticos import gerar_cpf
from lgpd_scan.detectors.base import Tipo
from lgpd_scan.report import (
    MOTIVO_RISCO,
    NOTA_SUSPEITAS,
    PROXIMO_PASSO,
    PROXIMO_PASSO_GENERICO,
    SEM_ACHADOS,
    nome_de_coluna_seguro,
    renderizar_json,
    renderizar_tabela,
    tabela_como_texto,
)
from lgpd_scan.scoring import Analise, Confianca, LinhaRelatorio, Risco

CHAVES_ANALISE = ["schema_version", "arquivo", "linhas", "risco", "colunas"]
CHAVES_COLUNA = [
    "coluna",
    "indice_coluna",
    "tipo",
    "contam",
    "suspeitas",
    "pct_preenchidas",
    "confianca",
    "amostra",
    "ambiguo",
]


def _linha(**campos: object) -> LinhaRelatorio:
    base: dict[str, object] = {
        "indice_coluna": 0,
        "coluna": "cpf",
        "tipo": Tipo.CPF,
        "contam": 998,
        "suspeitas": 0,
        "pct_preenchidas": 99.84,
        "confianca": Confianca.ALTA,
        "amostra": "***.172.244-**",
        "ambiguo": False,
    }
    base.update(campos)
    return LinhaRelatorio(**base)  # type: ignore[arg-type]


def _analise(
    *colunas: LinhaRelatorio,
    linhas: int = 1000,
    risco: Risco = Risco.ALTO,
    arquivo: str = "clientes.csv",
) -> Analise:
    return Analise(
        arquivo=arquivo,
        linhas=linhas,
        colunas=list(colunas),
        risco=risco,
        media_conta=frozenset(),
    )


def _tabela(analise: Analise, largura: int = 200, caminho: str | None = None) -> str:
    buffer = io.StringIO()
    console = Console(file=buffer, width=largura, force_terminal=False, legacy_windows=False)
    renderizar_tabela(analise, console, caminho=caminho)
    return buffer.getvalue()


def test_json_tem_as_chaves_e_os_tipos_do_esquema_v1() -> None:
    dados = json.loads(renderizar_json(_analise(_linha())))
    assert list(dados) == CHAVES_ANALISE
    assert dados["schema_version"] == 1
    assert dados["arquivo"] == "clientes.csv"
    assert dados["linhas"] == 1000
    assert dados["risco"] == "alto"
    (coluna,) = dados["colunas"]
    assert list(coluna) == CHAVES_COLUNA
    assert coluna["coluna"] == "cpf"
    assert coluna["indice_coluna"] == 0
    assert coluna["tipo"] == "cpf"
    assert coluna["contam"] == 998
    assert coluna["suspeitas"] == 0
    assert isinstance(coluna["pct_preenchidas"], float)
    assert coluna["confianca"] == "alta"
    assert coluna["amostra"] == "***.172.244-**"
    assert coluna["ambiguo"] is False


def test_json_mascara_o_nome_do_arquivo() -> None:
    cpf = gerar_cpf(random.Random(41), formatado=False)
    nome = f"extrato_{cpf}.csv"
    texto = renderizar_json(_analise(_linha(), arquivo=nome))
    assert cpf not in texto
    assert json.loads(texto)["arquivo"] == nome_de_coluna_seguro(nome)


def test_json_arredonda_pct_preenchidas_a_uma_casa() -> None:
    dados = json.loads(renderizar_json(_analise(_linha(pct_preenchidas=99.84999))))
    assert dados["colunas"][0]["pct_preenchidas"] == 99.8


def test_json_e_ascii_puro_e_devolve_nome_acentuado_intacto() -> None:
    saida = renderizar_json(_analise(_linha(coluna="situação 😀")))
    assert saida.isascii()
    assert json.loads(saida)["colunas"][0]["coluna"] == "situação 😀"


def test_json_sem_achados_tem_lista_vazia() -> None:
    dados = json.loads(renderizar_json(_analise(risco=Risco.NENHUM)))
    assert dados["colunas"] == []
    assert dados["risco"] == "nenhum"


def test_tabela_tem_o_titulo_com_milhar_em_ponto_e_risco_em_maiusculas() -> None:
    saida = _tabela(_analise(_linha()))
    assert "LGPD-Scan" in saida
    assert "clientes.csv · 1.000 linhas" in saida
    assert "risco ALTO" in saida


def test_tabela_tem_as_colunas_do_design_e_percentual_com_virgula() -> None:
    saida = _tabela(_analise(_linha()))
    cabecalho = next(linha for linha in saida.splitlines() if "Coluna" in linha)
    ordem = ["Coluna", "Tipo", "Contam", "Suspeitas", "% preench.", "Confiança", "Amostra"]
    posicoes = [cabecalho.index(nome) for nome in ordem]
    assert posicoes == sorted(posicoes)
    assert "99,8" in saida
    assert "99.8" not in saida
    assert "***.172.244-**" in saida
    assert "CPF" in saida


def test_tabela_mostra_a_nota_so_quando_ha_suspeitas() -> None:
    sem = _tabela(_analise(_linha()))
    com = _tabela(_analise(_linha(contam=0, suspeitas=3, confianca=Confianca.MEDIA)))
    nota = "Suspeitas não entram no risco. Use --incluir-suspeitas no anonymize para mascará-las."
    assert nota not in sem
    assert nota in com


def test_tabela_marca_a_linha_de_suspeita_e_a_ambigua() -> None:
    suspeita = _linha(coluna="codigo", contam=0, suspeitas=10, confianca=Confianca.MEDIA)
    ambigua = _linha(coluna="contato", tipo=Tipo.TELEFONE, ambiguo=True)
    saida = _tabela(_analise(suspeita, ambigua))
    linha_suspeita = next(linha for linha in saida.splitlines() if "codigo" in linha)
    linha_ambigua = next(linha for linha in saida.splitlines() if "contato" in linha)
    assert "(suspeita)" in linha_suspeita
    assert "(suspeita)" not in linha_ambigua
    assert "(amb.)" in linha_ambigua
    assert "(amb.)" not in linha_suspeita


def test_tabela_sem_achados_diz_que_nada_foi_encontrado() -> None:
    saida = _tabela(_analise(risco=Risco.NENHUM))
    assert "Nenhum dado pessoal encontrado." in saida
    assert "Coluna" not in saida


def test_tabela_nao_interpreta_markup_nem_emoji_do_nome_da_coluna() -> None:
    saida = _tabela(_analise(_linha(coluna="[bold]x[/bold] :smile:")))
    assert "[bold]x[/bold] :smile:" in saida


def test_tabela_nao_trunca_com_reticencias_em_console_estreito() -> None:
    longa = _linha(
        coluna="uma_coluna_com_nome_bem_comprido", amostra="m" + "*" * 30 + "@exemplo.com"
    )
    saida = _tabela(_analise(longa), largura=60)
    assert "…" not in saida
    assert saida.count("*") == 30  # a amostra inteira está lá, só dobrada em várias linhas


def test_painel_mostra_cabecalho_risco_e_motivo() -> None:
    saida = _tabela(_analise(_linha()))
    assert "LGPD-Scan" in saida
    assert "clientes.csv · 1.000 linhas" in saida
    assert "risco ALTO" in saida
    assert MOTIVO_RISCO[Risco.ALTO] in saida


@pytest.mark.parametrize("risco", list(Risco))
def test_motivo_de_cada_nivel(risco: Risco) -> None:
    saida = _tabela(_analise(_linha(), risco=risco), largura=200)
    assert f"risco {risco.value.upper()}" in saida
    assert MOTIVO_RISCO[risco] in saida


def test_contadores_somam_so_o_que_conta() -> None:
    a = _linha(coluna="cpf_a", contam=10, suspeitas=7)
    b = _linha(coluna="cpf_b", contam=5, suspeitas=0, indice_coluna=1)
    saida = _tabela(_analise(a, b))
    assert "15" in saida
    assert "22" not in saida
    for ausente in ("CNPJ", "E-mail", "Telefone"):
        assert ausente not in saida


def test_sem_achados_sem_contadores_nem_proximo_passo() -> None:
    saida = _tabela(_analise(risco=Risco.NENHUM), caminho="a.csv")
    assert SEM_ACHADOS in saida
    assert "risco NENHUM" in saida
    assert PROXIMO_PASSO not in saida
    for ausente in ("CPF", "CNPJ", "E-mail", "Telefone"):
        assert ausente not in saida


def test_so_suspeitas_tem_nota_e_nao_tem_proximo_passo() -> None:
    suspeita = _linha(contam=0, suspeitas=3, confianca=Confianca.MEDIA)
    saida = _tabela(_analise(suspeita, risco=Risco.NENHUM), caminho="a.csv")
    assert NOTA_SUSPEITAS in saida
    assert PROXIMO_PASSO not in saida
    assert "risco NENHUM" in saida


def test_proximo_passo_sugere_a_saida_anon() -> None:
    saida = _tabela(_analise(_linha()), caminho="dados.csv")
    assert "lgpd-scan anonymize dados.csv --output dados_anon.csv" in saida


def test_proximo_passo_com_espaco_usa_aspas() -> None:
    saida = _tabela(_analise(_linha()), caminho="meus dados.csv")
    assert '"meus dados.csv" --output "meus dados_anon.csv"' in saida


def test_markup_no_nome_do_arquivo_sai_literal() -> None:
    saida = _tabela(_analise(_linha(), arquivo="[bold]x:smile:.csv"))
    assert "[bold]x:smile:.csv" in saida
    assert "\N{SMILING FACE WITH SMILING EYES}" not in saida


def test_painel_em_cp1252_estrito() -> None:
    bruto = io.BytesIO()
    destino = io.TextIOWrapper(bruto, encoding="cp1252", errors="strict")
    console = Console(
        file=destino, force_terminal=False, width=80, highlight=False, legacy_windows=False
    )
    suspeita = _linha(coluna="codigo", contam=0, suspeitas=2, confianca=Confianca.MEDIA)
    renderizar_tabela(_analise(_linha(), suspeita), console, caminho="dados.csv")
    destino.flush()
    texto = bruto.getvalue().decode("cp1252")
    assert "?" not in texto
    assert "risco ALTO" in texto


def test_80_colunas_nao_corta_amostra() -> None:
    email = _linha(coluna="email", tipo=Tipo.EMAIL, amostra="c*******@example.com")
    saida = _tabela(_analise(email), largura=80)
    assert any("c*******@example.com" in linha for linha in saida.splitlines())
    assert "…" not in saida


def test_cabecalho_nao_ocupa_a_largura_toda() -> None:
    saida = _tabela(_analise(_linha()), largura=200)
    linhas = saida.splitlines()
    fim = next(i for i, linha in enumerate(linhas) if "╰" in linha)
    corpo = "clientes.csv · 1.000 linhas"
    assert all(len(linha) <= len(corpo) + 4 for linha in linhas[: fim + 1])


def test_proximo_passo_longo_fica_numa_linha() -> None:
    caminho = "d/" * 58 + "x.csv"
    saida = _tabela(_analise(_linha()), largura=80, caminho=caminho)
    comando = f"lgpd-scan anonymize {caminho} --output {'d/' * 58}x_anon.csv"
    assert any(comando in linha for linha in saida.splitlines())


def test_uma_linha_no_singular() -> None:
    saida = _tabela(_analise(_linha(), linhas=1))
    assert "clientes.csv · 1 linha" in saida
    assert "1 linhas" not in saida


def test_cpf_no_nome_do_arquivo_nao_aparece() -> None:
    cpf = gerar_cpf(random.Random(5), formatado=True)
    nome = f"extrato_{cpf}.csv"
    saida = _tabela(_analise(_linha(), arquivo=nome), caminho=nome)
    assert cpf not in saida
    assert PROXIMO_PASSO_GENERICO in saida


@pytest.mark.parametrize(
    "caminho",
    [
        "P&L.csv",
        "dados(1).csv",
        "o'brien.csv",
        "a$HOME.csv",
        "-dados.csv",
        "a\nb.csv",
        "a\x1b[31mb.csv",
        'a"b.csv',
        "a%PATH%.csv",
    ],
)
def test_caminho_nao_copiavel_usa_o_generico(caminho: str) -> None:
    saida = _tabela(_analise(_linha()), caminho=caminho)
    assert PROXIMO_PASSO_GENERICO in saida


def test_digitos_de_largura_total_nao_sao_copiaveis() -> None:
    cpf = gerar_cpf(random.Random(6), formatado=False)
    largo = "".join(chr(0xFF10 + int(d)) for d in cpf)
    nome = f"extrato_{largo}.csv"
    saida = _tabela(_analise(_linha()), caminho=nome)
    linha = next(x for x in saida.splitlines() if PROXIMO_PASSO in x)
    assert PROXIMO_PASSO_GENERICO in saida
    assert largo not in linha


def test_caminho_com_barra_invertida_vai_entre_aspas() -> None:
    saida = _tabela(_analise(_linha()), caminho="C:\\dados\\x.csv")
    assert '"C:\\dados\\x.csv" --output "C:\\dados\\x_anon.csv"' in saida


@pytest.mark.parametrize(
    ("caminho", "esperado"),
    [
        ("./x.csv", "./x.csv --output ./x_anon.csv"),
        ("..\\x.csv", '"..\\x.csv" --output "..\\x_anon.csv"'),
        ("a.d\\f", '"a.d\\f" --output "a.d\\f_anon"'),
    ],
)
def test_caminho_relativo_mantem_o_diretorio(caminho: str, esperado: str) -> None:
    saida = _tabela(_analise(_linha()), caminho=caminho)
    assert f"lgpd-scan anonymize {esperado}" in saida


def test_dois_pontos_fora_da_unidade_usa_o_generico() -> None:
    for caminho in ("ab:c.csv", "dir/a:b.csv", ":x.csv", "C:\\a:b.csv"):
        assert PROXIMO_PASSO_GENERICO in _tabela(_analise(_linha()), caminho=caminho)
    assert PROXIMO_PASSO_GENERICO not in _tabela(_analise(_linha()), caminho="C:x.csv")


def test_caminho_fora_da_codificacao_usa_o_generico() -> None:
    bruto = io.BytesIO()
    destino = io.TextIOWrapper(bruto, encoding="cp1252", errors="strict")
    console = Console(
        file=destino, force_terminal=False, width=80, highlight=False, legacy_windows=False
    )
    renderizar_tabela(_analise(_linha()), console, caminho="relatorio_日.csv")
    destino.flush()
    assert PROXIMO_PASSO_GENERICO in bruto.getvalue().decode("cp1252")


def test_markup_no_caminho_sai_literal() -> None:
    saida = _tabela(_analise(_linha()), caminho="[bold]x.csv")
    assert PROXIMO_PASSO_GENERICO in saida
    assert "[bold]x.csv" not in saida.replace("clientes.csv", "")


def test_80_colunas_com_os_quatro_contadores() -> None:
    amostras = {
        Tipo.CPF: "***.172.244-**",
        Tipo.CNPJ: "**.***.***/0001-**",
        Tipo.EMAIL: "c*******@example.com",
        Tipo.TELEFONE: "(51) 9****-9791",
    }
    colunas = [
        _linha(coluna=f"c{i}", indice_coluna=i, tipo=tipo, amostra=amostra)
        for i, (tipo, amostra) in enumerate(amostras.items())
    ]
    saida = _tabela(_analise(*colunas), largura=80)
    linhas = saida.splitlines()
    for amostra in amostras.values():
        assert any(amostra in linha for linha in linhas)
    for titulo in ("─ CPF ─", "─ CNPJ ─", "─ E-mail ─", "─ Telefone ─"):
        assert titulo in saida


def test_controle_no_nome_do_cabecalho_vira_interrogacao() -> None:
    saida = _tabela(_analise(_linha(), arquivo="a\x1bb.csv"))
    assert "\x1b" not in saida
    assert "a?b.csv" in saida


def test_arquivo_nunca_tem_ansi(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FORCE_COLOR", "1")
    texto = tabela_como_texto(_analise(_linha()), caminho="a.csv")
    assert "\x1b" not in texto
    assert "risco ALTO" in texto
