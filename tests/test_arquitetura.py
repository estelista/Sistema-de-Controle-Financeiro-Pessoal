import ast
from decimal import Decimal
from pathlib import Path

import pytest

RAIZ_PACOTE = Path(__file__).resolve().parent.parent / "financeiro"

CAMADAS = ("dominio", "aplicacao", "infraestrutura", "entrada")

PERMITIDAS = {
    "dominio": {"dominio"},
    "aplicacao": {"dominio", "aplicacao"},
    "infraestrutura": {"dominio", "aplicacao", "infraestrutura"},
    "entrada": {"dominio", "aplicacao", "entrada", "composicao"},
}

BIBLIOTECAS_DE_PERSISTENCIA = {"sqlite3", "sqlalchemy", "peewee"}


def _arquivos_da_camada(camada: str) -> list[Path]:
    return sorted((RAIZ_PACOTE / camada).rglob("*.py"))


def _modulos_importados(arquivo: Path) -> set[str]:
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    modulos = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            modulos.update(alias.name for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            modulos.add(no.module)
    return modulos


def _camadas_importadas(arquivo: Path) -> set[str]:
    camadas = set()
    for modulo in _modulos_importados(arquivo):
        partes = modulo.split(".")
        if partes[0] == "financeiro" and len(partes) > 1:
            camadas.add(partes[1])
    return camadas


def _violacoes(camada: str) -> list[str]:
    violacoes = []
    for arquivo in _arquivos_da_camada(camada):
        proibidas = _camadas_importadas(arquivo) - PERMITIDAS[camada]
        for proibida in sorted(proibidas):
            violacoes.append(f"{arquivo.relative_to(RAIZ_PACOTE)} importa {proibida}")
    return violacoes


@pytest.mark.parametrize("camada", CAMADAS)
def test_camada_so_importa_o_que_a_regra_permite(camada: str) -> None:
    assert _violacoes(camada) == []


@pytest.mark.parametrize("camada", ["dominio", "aplicacao"])
def test_camadas_internas_nao_conhecem_biblioteca_de_persistencia(camada: str) -> None:
    encontradas = []
    for arquivo in _arquivos_da_camada(camada):
        raizes = {modulo.split(".")[0] for modulo in _modulos_importados(arquivo)}
        for biblioteca in sorted(raizes & BIBLIOTECAS_DE_PERSISTENCIA):
            encontradas.append(f"{arquivo.relative_to(RAIZ_PACOTE)} importa {biblioteca}")
    assert encontradas == []


def test_nao_ha_import_relativo_que_escape_da_verificacao() -> None:
    relativos = []
    for arquivo in sorted(RAIZ_PACOTE.rglob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom) and no.level > 0:
                relativos.append(str(arquivo.relative_to(RAIZ_PACOTE)))
    assert relativos == []


def test_fora_das_camadas_so_existe_a_raiz_de_composicao() -> None:
    soltos = sorted(arquivo.name for arquivo in RAIZ_PACOTE.glob("*.py"))
    assert soltos == ["__init__.py", "composicao.py"]


def test_todas_as_pastas_do_pacote_sao_camadas_conhecidas() -> None:
    pastas = sorted(
        pasta.name for pasta in RAIZ_PACOTE.iterdir() if pasta.is_dir() and pasta.name != "__pycache__"
    )
    assert pastas == sorted(CAMADAS)


@pytest.mark.xfail(
    strict=True,
    reason="divida conhecida: valores monetarios ainda sao float; o certo seria Decimal ou centavos inteiros",
)
def test_valores_monetarios_usam_decimal() -> None:
    from datetime import date

    from financeiro.dominio.categoria import Categoria
    from financeiro.dominio.lancamento import Lancamento

    lancamento = Lancamento("Mercado", 10.0, date(2026, 8, 1), Categoria("Alimentacao"), "debito")
    assert isinstance(lancamento.valor, Decimal)
