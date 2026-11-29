from datetime import date

import pytest

from financeiro.aplicacao.fechamentos import ConsultarPeriodo, FecharPeriodo, ReabrirPeriodo
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import ContaNaoEncontradaError, FechamentoNaoEncontradoError, TransicaoInvalidaError
from financeiro.dominio.eventos import PeriodoFechado, PeriodoReaberto
from financeiro.dominio.fechamento import StatusFechamento
from financeiro.dominio.lancamento import Lancamento


@pytest.fixture
def conta(ambiente) -> Conta:
    conta = ambiente.contas.adicionar(Conta("Carteira", 0.0))
    ambiente.lancamentos.adicionar(Lancamento("Salario", 3000.0, date(2026, 8, 5), Categoria("Salario"), "credito", conta.id))
    ambiente.lancamentos.adicionar(Lancamento("Mercado", 200.0, date(2026, 8, 9), Categoria("Alimentacao"), "debito", conta.id))
    return conta


def _fechar(ambiente) -> FecharPeriodo:
    return FecharPeriodo(ambiente.contas, ambiente.lancamentos, ambiente.fechamentos, ambiente.unidade_de_trabalho, ambiente.barramento)


def _reabrir(ambiente) -> ReabrirPeriodo:
    return ReabrirPeriodo(ambiente.fechamentos, ambiente.unidade_de_trabalho, ambiente.barramento)


def test_fechar_salva_o_status_e_anuncia_o_saldo(ambiente, conta) -> None:
    fechamento = _fechar(ambiente).executar(conta.id, "2026-08")
    assert ambiente.fechamentos.obter_por_periodo(conta.id, "2026-08").status == StatusFechamento.FECHADO
    assert ambiente.barramento.publicados == [PeriodoFechado(fechamento.id, conta.id, "2026-08", 2800.0)]


def test_fechar_duas_vezes_e_recusado_sem_novo_anuncio(ambiente, conta) -> None:
    _fechar(ambiente).executar(conta.id, "2026-08")
    with pytest.raises(TransicaoInvalidaError):
        _fechar(ambiente).executar(conta.id, "2026-08")
    assert ambiente.barramento.tipos() == ["PeriodoFechado"]


def test_reabrir_e_fechar_de_novo_usa_o_mesmo_fechamento(ambiente, conta) -> None:
    primeiro = _fechar(ambiente).executar(conta.id, "2026-08")
    _reabrir(ambiente).executar(conta.id, "2026-08")
    segundo = _fechar(ambiente).executar(conta.id, "2026-08")
    assert primeiro.id == segundo.id
    assert len(ambiente.fechamentos.listar()) == 1
    assert ambiente.barramento.tipos() == ["PeriodoFechado", "PeriodoReaberto", "PeriodoFechado"]
    assert ambiente.barramento.publicados[1] == PeriodoReaberto(primeiro.id, conta.id, "2026-08")


def test_reabrir_periodo_que_nunca_foi_fechado(ambiente, conta) -> None:
    with pytest.raises(FechamentoNaoEncontradoError):
        _reabrir(ambiente).executar(conta.id, "2026-08")


def test_reabrir_periodo_aberto_e_transicao_invalida(ambiente, conta) -> None:
    _fechar(ambiente).executar(conta.id, "2026-08")
    _reabrir(ambiente).executar(conta.id, "2026-08")
    with pytest.raises(TransicaoInvalidaError):
        _reabrir(ambiente).executar(conta.id, "2026-08")
    assert ambiente.fechamentos.obter_por_periodo(conta.id, "2026-08").status == StatusFechamento.ABERTO


def test_fechar_periodo_de_conta_inexistente(ambiente) -> None:
    with pytest.raises(ContaNaoEncontradaError):
        _fechar(ambiente).executar(99, "2026-08")


def test_periodo_em_formato_errado(ambiente, conta) -> None:
    with pytest.raises(ValueError):
        _fechar(ambiente).executar(conta.id, "agosto")


def test_consultar_periodo_nunca_fechado_devolve_aberto(ambiente, conta) -> None:
    periodo = ConsultarPeriodo(ambiente.contas, ambiente.lancamentos, ambiente.fechamentos).executar(conta.id, "2026-08")
    assert periodo.status == StatusFechamento.ABERTO
    assert periodo.quantidade_lancamentos() == 2
    assert ambiente.fechamentos.listar() == []
