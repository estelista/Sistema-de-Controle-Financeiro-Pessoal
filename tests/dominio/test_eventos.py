from dataclasses import FrozenInstanceError

import pytest

from financeiro.dominio.eventos import ContaAberta, ExtratoImportado, LancamentoRegistrado, PeriodoFechado


def test_eventos_sao_imutaveis() -> None:
    evento = LancamentoRegistrado(1, 1, "debito", 50.0, "Alimentacao", 450.0)
    with pytest.raises(FrozenInstanceError):
        evento.valor = 10.0


def test_eventos_com_os_mesmos_dados_sao_iguais() -> None:
    assert ContaAberta(1, "Carteira", 0.0) == ContaAberta(1, "Carteira", 0.0)


def test_eventos_carregam_identificadores_e_nao_objetos() -> None:
    eventos = [
        ContaAberta(1, "Carteira", 0.0),
        LancamentoRegistrado(1, 1, "debito", 50.0, "Alimentacao", 450.0),
        ExtratoImportado(1, "alfa", 3),
        PeriodoFechado(1, 1, "2026-08", 100.0),
    ]
    for evento in eventos:
        for valor in vars(evento).values():
            assert isinstance(valor, (int, float, str))
