from datetime import date

import pytest

from financeiro.aplicacao.lancamentos import RegistrarLancamento
from financeiro.aplicacao.manipuladores import (
    AlertarGastoAlto,
    AlertarSaldoNegativo,
    AvisarImportacaoConcluida,
    RegistrarFalhaDeManipulador,
    RegistrarNaAuditoria,
)
from financeiro.dominio.conta import Conta
from financeiro.dominio.eventos import ContaAberta, ExtratoImportado, LancamentoRegistrado
from financeiro.infraestrutura.auditoria_em_memoria import RegistroAuditoriaEmMemoria
from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria


def _registrado(tipo: str = "debito", valor: float = 50.0, saldo_apos: float = 100.0) -> LancamentoRegistrado:
    return LancamentoRegistrado(1, 1, tipo, valor, "Alimentacao", saldo_apos)


class TestRegistrarNaAuditoria:

    def test_grava_o_nome_e_os_dados_do_evento(self) -> None:
        registro = RegistroAuditoriaEmMemoria()
        RegistrarNaAuditoria(registro)(ContaAberta(1, "Carteira", 10.0))
        assert registro.listar() == [("ContaAberta", {"conta_id": 1, "nome": "Carteira", "saldo_inicial": 10.0})]


class TestAlertarSaldoNegativo:

    def test_avisa_quando_o_saldo_fica_negativo(self, notificador) -> None:
        AlertarSaldoNegativo(notificador)(_registrado(saldo_apos=-20.0))
        assert len(notificador.mensagens) == 1
        assert "-20.00" in notificador.mensagens[0]

    def test_fica_quieto_com_saldo_positivo_ou_zero(self, notificador) -> None:
        alerta = AlertarSaldoNegativo(notificador)
        alerta(_registrado(saldo_apos=0.0))
        alerta(_registrado(saldo_apos=10.0))
        assert notificador.mensagens == []


class TestAlertarGastoAlto:

    def test_avisa_debito_a_partir_do_limite(self, notificador) -> None:
        AlertarGastoAlto(notificador, 1000.0)(_registrado(valor=1000.0))
        assert len(notificador.mensagens) == 1

    def test_ignora_debito_abaixo_do_limite_e_credito_alto(self, notificador) -> None:
        alerta = AlertarGastoAlto(notificador, 1000.0)
        alerta(_registrado(valor=999.99))
        alerta(_registrado(tipo="credito", valor=5000.0))
        assert notificador.mensagens == []

    def test_limite_precisa_ser_positivo(self, notificador) -> None:
        with pytest.raises(ValueError):
            AlertarGastoAlto(notificador, 0)


class TestAvisarImportacaoConcluida:

    def test_informa_a_quantidade_e_o_banco(self, notificador) -> None:
        AvisarImportacaoConcluida(notificador)(ExtratoImportado(1, "beta", 4))
        assert "4 lancamento(s)" in notificador.mensagens[0]
        assert "beta" in notificador.mensagens[0]


class TestRegistrarFalhaDeManipulador:

    def test_registra_evento_manipulador_e_erro(self) -> None:
        registro = RegistroAuditoriaEmMemoria()
        RegistrarFalhaDeManipulador(registro)(_registrado(), AlertarSaldoNegativo(None), RuntimeError("caiu"))
        assert registro.listar() == [
            (
                "FalhaDeManipulador",
                {"evento": "LancamentoRegistrado", "manipulador": "AlertarSaldoNegativo", "erro": "RuntimeError: caiu"},
            )
        ]


class NotificadorForaDoAr:

    def notificar(self, mensagem: str) -> None:
        raise ConnectionError("servico de mensagens indisponivel")


def test_reacao_que_falha_nao_desfaz_o_lancamento_e_fica_registrada(ambiente, notificador) -> None:
    auditoria = RegistroAuditoriaEmMemoria()
    barramento = BarramentoEmMemoria(ao_falhar=RegistrarFalhaDeManipulador(auditoria))
    barramento.inscrever(LancamentoRegistrado, AlertarSaldoNegativo(NotificadorForaDoAr()))
    barramento.inscrever(LancamentoRegistrado, AlertarGastoAlto(notificador, 100.0))
    barramento.inscrever(LancamentoRegistrado, RegistrarNaAuditoria(auditoria))
    conta = ambiente.contas.adicionar(Conta("Carteira", 50.0))
    registrar = RegistrarLancamento(
        ambiente.contas, ambiente.lancamentos, ambiente.fechamentos, ambiente.unidade_de_trabalho, barramento, ambiente.categorizador
    )

    lancamento = registrar.executar(conta.id, "Mercado", 200.0, date(2026, 8, 3), "debito")

    assert ambiente.lancamentos.obter(lancamento.id).valor == 200.0
    assert ambiente.contas.obter(conta.id).saldo == -150.0
    assert len(notificador.mensagens) == 1
    nomes = [nome for nome, _ in auditoria.listar()]
    assert nomes == ["FalhaDeManipulador", "LancamentoRegistrado"]
    assert "ConnectionError" in auditoria.listar()[0][1]["erro"]
