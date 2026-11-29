from datetime import date

import pytest

from financeiro.dominio.periodo import periodo_de, validar_periodo


def test_periodo_de_uma_data() -> None:
    assert periodo_de(date(2026, 1, 31)) == "2026-01"


@pytest.mark.parametrize("periodo", ["2026-08", "1999-12"])
def test_periodo_valido(periodo: str) -> None:
    assert validar_periodo(periodo) == periodo


@pytest.mark.parametrize("periodo", ["2026-13", "2026-8", "08-2026", "agosto", ""])
def test_periodo_invalido_lanca_erro(periodo: str) -> None:
    with pytest.raises(ValueError):
        validar_periodo(periodo)
