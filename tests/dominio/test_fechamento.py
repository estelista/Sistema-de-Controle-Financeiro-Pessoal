from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.erros import PeriodoFechadoError, TransicaoInvalidaError
from financeiro.dominio.fechamento import Fechamento, StatusFechamento
from financeiro.dominio.lancamento import Lancamento

CAT = Categoria("Alimentacao")


def _lancamento(descricao: str, valor: float, tipo: str, data: date = date(2026, 8, 1), conta_id: int | None = None) -> Lancamento:
    return Lancamento(descricao, valor, data, CAT, tipo, conta_id)


class TestTotaisDoFechamento:

    def test_soma_debitos_e_creditos(self) -> None:
        fechamento = Fechamento("2026-08", [_lancamento("Mercado", 150.0, "debito"), _lancamento("Salario", 3000.0, "credito")])
        assert fechamento.quantidade_lancamentos() == 2
        assert fechamento.total_debitos() == 150.0
        assert fechamento.total_creditos() == 3000.0
        assert fechamento.saldo() == 2850.0

    def test_sem_lancamentos(self) -> None:
        fechamento = Fechamento("2026-08", [])
        assert fechamento.quantidade_lancamentos() == 0
        assert fechamento.saldo() == 0.0

    def test_lista_devolvida_e_uma_copia(self) -> None:
        fechamento = Fechamento("2026-08", [_lancamento("Mercado", 10.0, "debito")])
        fechamento.lancamentos.clear()
        assert fechamento.quantidade_lancamentos() == 1


class TestInvariantesDoFechamento:

    def test_periodo_em_formato_errado_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            Fechamento("08/2026", [])

    def test_lancamento_de_outro_mes_e_recusado(self) -> None:
        with pytest.raises(ValueError):
            Fechamento("2026-08", [_lancamento("Mercado", 10.0, "debito", date(2026, 9, 1))])

    def test_lancamento_de_outra_conta_e_recusado(self) -> None:
        with pytest.raises(ValueError):
            Fechamento("2026-08", [_lancamento("Mercado", 10.0, "debito", conta_id=2)], conta_id=1)


class TestTransicoesDoFechamento:

    def test_nasce_aberto(self) -> None:
        fechamento = Fechamento("2026-08", [])
        assert fechamento.status == StatusFechamento.ABERTO
        assert not fechamento.esta_fechado()

    def test_aberto_pode_ser_fechado(self) -> None:
        fechamento = Fechamento("2026-08", [])
        fechamento.fechar()
        assert fechamento.status == StatusFechamento.FECHADO

    def test_fechar_duas_vezes_e_transicao_invalida(self) -> None:
        fechamento = Fechamento("2026-08", [])
        fechamento.fechar()
        with pytest.raises(TransicaoInvalidaError):
            fechamento.fechar()

    def test_fechado_pode_ser_reaberto(self) -> None:
        fechamento = Fechamento("2026-08", [])
        fechamento.fechar()
        fechamento.reabrir()
        assert fechamento.status == StatusFechamento.ABERTO

    def test_reabrir_o_que_esta_aberto_e_transicao_invalida(self) -> None:
        with pytest.raises(TransicaoInvalidaError):
            Fechamento("2026-08", []).reabrir()

    def test_periodo_fechado_nao_aceita_lancamentos(self) -> None:
        fechamento = Fechamento("2026-08", [])
        fechamento.fechar()
        with pytest.raises(PeriodoFechadoError):
            fechamento.garantir_aberto()

    def test_periodo_aberto_aceita_lancamentos(self) -> None:
        Fechamento("2026-08", []).garantir_aberto()
