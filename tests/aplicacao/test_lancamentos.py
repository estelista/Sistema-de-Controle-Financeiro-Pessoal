from datetime import date

import pytest

from financeiro.aplicacao.lancamentos import ListarLancamentos, RecategorizarLancamento, RegistrarLancamento
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import ContaNaoEncontradaError, LancamentoNaoEncontradoError, PeriodoFechadoError
from financeiro.dominio.eventos import LancamentoRecategorizado, LancamentoRegistrado
from financeiro.dominio.fechamento import Fechamento


def _registrar(ambiente, contas=None) -> RegistrarLancamento:
    return RegistrarLancamento(
        contas or ambiente.contas,
        ambiente.lancamentos,
        ambiente.fechamentos,
        ambiente.unidade_de_trabalho,
        ambiente.barramento,
        ambiente.categorizador,
    )


@pytest.fixture
def conta(ambiente) -> Conta:
    return ambiente.contas.adicionar(Conta("Carteira", 500.0))


def test_debito_salva_o_lancamento_e_atualiza_o_saldo(ambiente, conta) -> None:
    lancamento = _registrar(ambiente).executar(conta.id, "Mercado", 120.0, date(2026, 8, 3), "debito")
    assert ambiente.lancamentos.obter(lancamento.id).valor == 120.0
    assert ambiente.contas.obter(conta.id).saldo == 380.0


def test_anuncia_o_lancamento_com_o_saldo_resultante(ambiente, conta) -> None:
    lancamento = _registrar(ambiente).executar(conta.id, "Mercado", 120.0, date(2026, 8, 3), "debito")
    assert ambiente.barramento.publicados == [
        LancamentoRegistrado(lancamento.id, conta.id, "debito", 120.0, "Alimentacao", 380.0)
    ]


def test_categoria_informada_e_respeitada(ambiente, conta) -> None:
    lancamento = _registrar(ambiente).executar(conta.id, "Mercado", 10.0, date(2026, 8, 3), "debito", "Lazer")
    assert lancamento.categoria == Categoria("Lazer")


def test_sem_categoria_a_cadeia_decide(ambiente, conta) -> None:
    registrar = _registrar(ambiente)
    assert registrar.executar(conta.id, "Mercado X", 10.0, date(2026, 8, 3), "debito").categoria == Categoria("Alimentacao")
    assert registrar.executar(conta.id, "Pix", 10.0, date(2026, 8, 3), "credito").categoria == Categoria("Receitas")


def test_conta_inexistente_nao_anuncia_nada(ambiente) -> None:
    with pytest.raises(ContaNaoEncontradaError):
        _registrar(ambiente).executar(99, "Mercado", 10.0, date(2026, 8, 3), "debito")
    assert ambiente.barramento.publicados == []


def test_periodo_fechado_recusa_e_nao_altera_nada(ambiente, conta) -> None:
    fechamento = Fechamento("2026-08", [], conta.id)
    fechamento.fechar()
    ambiente.fechamentos.adicionar(fechamento)

    with pytest.raises(PeriodoFechadoError):
        _registrar(ambiente).executar(conta.id, "Mercado", 10.0, date(2026, 8, 3), "debito")

    assert ambiente.lancamentos.listar() == []
    assert ambiente.contas.obter(conta.id).saldo == 500.0
    assert ambiente.barramento.publicados == []


def test_outro_periodo_continua_aceitando(ambiente, conta) -> None:
    fechamento = Fechamento("2026-08", [], conta.id)
    fechamento.fechar()
    ambiente.fechamentos.adicionar(fechamento)
    _registrar(ambiente).executar(conta.id, "Mercado", 10.0, date(2026, 9, 1), "debito")
    assert len(ambiente.lancamentos.listar()) == 1


def test_valor_invalido_nao_salva(ambiente, conta) -> None:
    with pytest.raises(ValueError):
        _registrar(ambiente).executar(conta.id, "Mercado", -10.0, date(2026, 8, 3), "debito")
    assert ambiente.lancamentos.listar() == []


class ContasQueFalhamAoAtualizar:

    def __init__(self, reais) -> None:
        self._reais = reais

    def obter(self, conta_id):
        return self._reais.obter(conta_id)

    def atualizar(self, conta):
        raise RuntimeError("disco cheio")


def test_lancamento_e_saldo_sao_atomicos(ambiente, conta) -> None:
    registrar = _registrar(ambiente, contas=ContasQueFalhamAoAtualizar(ambiente.contas))
    with pytest.raises(RuntimeError):
        registrar.executar(conta.id, "Mercado", 10.0, date(2026, 8, 3), "debito")
    assert ambiente.lancamentos.listar() == []
    assert ambiente.contas.obter(conta.id).saldo == 500.0
    assert ambiente.barramento.publicados == []


def test_listar_lancamentos_por_conta_e_periodo(ambiente, conta) -> None:
    registrar = _registrar(ambiente)
    registrar.executar(conta.id, "Agosto", 10.0, date(2026, 8, 3), "debito")
    registrar.executar(conta.id, "Setembro", 10.0, date(2026, 9, 3), "debito")
    listar = ListarLancamentos(ambiente.contas, ambiente.lancamentos)
    assert len(listar.executar(conta.id)) == 2
    assert [l.descricao for l in listar.executar(conta.id, "2026-09")] == ["Setembro"]


def test_listar_lancamentos_de_conta_inexistente(ambiente) -> None:
    with pytest.raises(ContaNaoEncontradaError):
        ListarLancamentos(ambiente.contas, ambiente.lancamentos).executar(99)


def _recategorizar(ambiente) -> RecategorizarLancamento:
    return RecategorizarLancamento(ambiente.lancamentos, ambiente.fechamentos, ambiente.unidade_de_trabalho, ambiente.barramento)


def test_recategorizar_corrige_o_que_a_cadeia_errou(ambiente, conta) -> None:
    lancamento = _registrar(ambiente).executar(conta.id, "Livraria", 40.0, date(2026, 8, 3), "debito")
    _recategorizar(ambiente).executar(lancamento.id, "Educacao")
    assert ambiente.lancamentos.obter(lancamento.id).categoria == Categoria("Educacao")
    assert ambiente.barramento.publicados[-1] == LancamentoRecategorizado(lancamento.id, conta.id, "Importado", "Educacao")


def test_recategorizar_em_periodo_fechado_e_recusado(ambiente, conta) -> None:
    lancamento = _registrar(ambiente).executar(conta.id, "Livraria", 40.0, date(2026, 8, 3), "debito")
    fechamento = Fechamento("2026-08", ambiente.lancamentos.listar_por_periodo(conta.id, "2026-08"), conta.id)
    fechamento.fechar()
    ambiente.fechamentos.adicionar(fechamento)
    with pytest.raises(PeriodoFechadoError):
        _recategorizar(ambiente).executar(lancamento.id, "Educacao")
    assert ambiente.lancamentos.obter(lancamento.id).categoria == Categoria("Importado")


def test_recategorizar_lancamento_inexistente(ambiente) -> None:
    with pytest.raises(LancamentoNaoEncontradoError):
        _recategorizar(ambiente).executar(99, "Educacao")
