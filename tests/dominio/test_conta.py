from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import IdentidadeJaAtribuidaError
from financeiro.dominio.lancamento import Lancamento


def _lancamento(tipo: str, valor: float = 100.0, conta_id: int | None = 1) -> Lancamento:
    return Lancamento("Teste", valor, date(2026, 8, 1), Categoria("Geral"), tipo, conta_id)


class TestConta:

    def test_saldo_inicial(self) -> None:
        assert Conta("Carteira", 100.0).saldo == 100.0

    def test_saldo_padrao_e_zero(self) -> None:
        assert Conta("Carteira").saldo == 0.0

    def test_nome_vazio_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            Conta("   ")

    def test_creditar_aumenta_o_saldo(self) -> None:
        conta = Conta("Carteira", 100.0)
        conta.creditar(50.0)
        assert conta.saldo == 150.0

    def test_debitar_diminui_o_saldo(self) -> None:
        conta = Conta("Carteira", 100.0)
        conta.debitar(30.0)
        assert conta.saldo == 70.0

    @pytest.mark.parametrize("valor", [0, -10.0])
    def test_creditar_valor_nao_positivo_lanca_erro(self, valor: float) -> None:
        with pytest.raises(ValueError):
            Conta("Carteira").creditar(valor)

    @pytest.mark.parametrize("valor", [0, -10.0])
    def test_debitar_valor_nao_positivo_lanca_erro(self, valor: float) -> None:
        with pytest.raises(ValueError):
            Conta("Carteira").debitar(valor)

    def test_pode_ficar_negativa_e_sabe_disso(self) -> None:
        conta = Conta("Carteira", 10.0)
        conta.debitar(50.0)
        assert conta.saldo == -40.0
        assert conta.esta_negativa()


class TestIdentidadeDaConta:

    def test_conta_nova_nao_tem_id(self) -> None:
        assert Conta("Carteira").id is None

    def test_id_so_pode_ser_atribuido_uma_vez(self) -> None:
        conta = Conta("Carteira")
        conta.atribuir_id(1)
        with pytest.raises(IdentidadeJaAtribuidaError):
            conta.atribuir_id(2)

    def test_reconstituir_devolve_a_conta_com_id(self) -> None:
        conta = Conta.reconstituir(7, "Poupanca", 250.0)
        assert (conta.id, conta.nome, conta.saldo) == (7, "Poupanca", 250.0)


class TestAplicarLancamento:

    def test_debito_diminui_o_saldo(self) -> None:
        conta = Conta.reconstituir(1, "Carteira", 500.0)
        conta.aplicar(_lancamento("debito"))
        assert conta.saldo == 400.0

    def test_credito_aumenta_o_saldo(self) -> None:
        conta = Conta.reconstituir(1, "Carteira", 500.0)
        conta.aplicar(_lancamento("credito"))
        assert conta.saldo == 600.0

    def test_lancamento_de_outra_conta_e_recusado(self) -> None:
        conta = Conta.reconstituir(1, "Carteira", 500.0)
        with pytest.raises(ValueError):
            conta.aplicar(_lancamento("debito", conta_id=2))
        assert conta.saldo == 500.0
