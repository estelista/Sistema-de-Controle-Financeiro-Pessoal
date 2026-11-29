import pytest

from financeiro.aplicacao.contas import AbrirConta, ConsultarConta, ListarContas
from financeiro.dominio.erros import ContaJaExisteError, ContaNaoEncontradaError
from financeiro.dominio.eventos import ContaAberta


def test_abrir_conta_salva_e_anuncia(ambiente) -> None:
    conta = AbrirConta(ambiente.contas, ambiente.unidade_de_trabalho, ambiente.barramento).executar("Carteira", 100.0)
    assert ambiente.contas.obter(conta.id).saldo == 100.0
    assert ambiente.barramento.publicados == [ContaAberta(conta.id, "Carteira", 100.0)]


def test_nome_repetido_nao_salva_nem_anuncia(ambiente) -> None:
    abrir = AbrirConta(ambiente.contas, ambiente.unidade_de_trabalho, ambiente.barramento)
    abrir.executar("Carteira")
    with pytest.raises(ContaJaExisteError):
        abrir.executar("Carteira")
    assert len(ambiente.contas.listar()) == 1
    assert ambiente.barramento.tipos() == ["ContaAberta"]


def test_nome_vazio_e_recusado(ambiente) -> None:
    with pytest.raises(ValueError):
        AbrirConta(ambiente.contas, ambiente.unidade_de_trabalho, ambiente.barramento).executar("  ")
    assert ambiente.barramento.publicados == []


def test_consultar_e_listar(ambiente) -> None:
    abrir = AbrirConta(ambiente.contas, ambiente.unidade_de_trabalho, ambiente.barramento)
    carteira = abrir.executar("Carteira")
    abrir.executar("Poupanca")
    assert ConsultarConta(ambiente.contas).executar(carteira.id).nome == "Carteira"
    assert [c.nome for c in ListarContas(ambiente.contas).executar()] == ["Carteira", "Poupanca"]


def test_consultar_conta_inexistente(ambiente) -> None:
    with pytest.raises(ContaNaoEncontradaError):
        ConsultarConta(ambiente.contas).executar(42)
