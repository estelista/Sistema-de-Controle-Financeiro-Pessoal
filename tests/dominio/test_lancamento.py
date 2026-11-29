from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.erros import IdentidadeJaAtribuidaError
from financeiro.dominio.lancamento import Lancamento


@pytest.fixture
def categoria() -> Categoria:
    return Categoria("Alimentacao")


class TestLancamento:

    def test_cria_lancamento_valido(self, categoria) -> None:
        lancamento = Lancamento("Mercado", 150.0, date(2026, 8, 1), categoria, "debito", 3)
        assert lancamento.descricao == "Mercado"
        assert lancamento.valor == 150.0
        assert lancamento.categoria == categoria
        assert lancamento.conta_id == 3
        assert lancamento.eh_debito()
        assert not lancamento.eh_credito()

    @pytest.mark.parametrize("valor", [0, -1.0])
    def test_valor_nao_positivo_lanca_erro(self, categoria, valor: float) -> None:
        with pytest.raises(ValueError):
            Lancamento("Mercado", valor, date(2026, 8, 1), categoria, "debito")

    def test_tipo_invalido_lanca_erro(self, categoria) -> None:
        with pytest.raises(ValueError):
            Lancamento("Mercado", 10.0, date(2026, 8, 1), categoria, "saque")

    def test_descricao_vazia_lanca_erro(self, categoria) -> None:
        with pytest.raises(ValueError):
            Lancamento("  ", 10.0, date(2026, 8, 1), categoria, "debito")

    def test_periodo_vem_da_data(self, categoria) -> None:
        assert Lancamento("Mercado", 10.0, date(2026, 3, 9), categoria, "debito").periodo == "2026-03"

    def test_valor_nao_tem_setter(self, categoria) -> None:
        lancamento = Lancamento("Mercado", 10.0, date(2026, 8, 1), categoria, "debito")
        with pytest.raises(AttributeError):
            lancamento.valor = 999.0

    def test_recategorizar_troca_so_a_categoria(self, categoria) -> None:
        lancamento = Lancamento("Mercado", 10.0, date(2026, 8, 1), categoria, "debito")
        lancamento.recategorizar(Categoria("Lazer"))
        assert lancamento.categoria == Categoria("Lazer")
        assert lancamento.valor == 10.0


class TestIdentidadeDoLancamento:

    def test_novo_lancamento_nao_tem_id(self, categoria) -> None:
        assert Lancamento("Mercado", 10.0, date(2026, 8, 1), categoria, "debito").id is None

    def test_id_so_pode_ser_atribuido_uma_vez(self, categoria) -> None:
        lancamento = Lancamento("Mercado", 10.0, date(2026, 8, 1), categoria, "debito")
        lancamento.atribuir_id(1)
        with pytest.raises(IdentidadeJaAtribuidaError):
            lancamento.atribuir_id(2)

    def test_reconstituir_continua_validando(self, categoria) -> None:
        with pytest.raises(ValueError):
            Lancamento.reconstituir(1, "Mercado", -5.0, date(2026, 8, 1), categoria, "debito", 1)
