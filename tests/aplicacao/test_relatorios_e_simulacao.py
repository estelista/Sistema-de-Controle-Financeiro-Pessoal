from datetime import date

import pytest

from financeiro.aplicacao.fechamentos import ConsultarPeriodo
from financeiro.aplicacao.portas import ExportadorRelatorio, FabricaExportador, FormatoRelatorio
from financeiro.aplicacao.relatorios import ExportarExtrato, GerarExtrato
from financeiro.aplicacao.simulacao import SimularAplicacao
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.estrategia_rendimento import CriadorEstrategiaRendimento, ModalidadeRendimento
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.lancamento import Lancamento


class ExportadorQueGrava(ExportadorRelatorio):

    def __init__(self) -> None:
        self.recebido: tuple[Extrato, str] | None = None

    def exportar(self, extrato: Extrato, caminho_saida: str) -> str:
        self.recebido = (extrato, caminho_saida)
        return caminho_saida


class FabricaExportadorFake(FabricaExportador):

    def __init__(self, exportador: ExportadorRelatorio) -> None:
        self._exportador = exportador
        self.formatos: list[FormatoRelatorio] = []

    def criar(self, formato: FormatoRelatorio) -> ExportadorRelatorio:
        self.formatos.append(formato)
        return self._exportador


@pytest.fixture
def gerar_extrato(ambiente) -> GerarExtrato:
    return GerarExtrato(ConsultarPeriodo(ambiente.contas, ambiente.lancamentos, ambiente.fechamentos))


@pytest.fixture
def conta(ambiente) -> Conta:
    conta = ambiente.contas.adicionar(Conta("Carteira"))
    ambiente.lancamentos.adicionar(Lancamento("Salario", 3000.0, date(2026, 8, 5), Categoria("Salario"), "credito", conta.id))
    ambiente.lancamentos.adicionar(Lancamento("Mercado", 150.0, date(2026, 8, 9), Categoria("Alimentacao"), "debito", conta.id))
    ambiente.lancamentos.adicionar(Lancamento("Outro mes", 99.0, date(2026, 9, 1), Categoria("X"), "debito", conta.id))
    return conta


def test_extrato_considera_so_o_periodo(gerar_extrato, conta) -> None:
    extrato = gerar_extrato.executar(conta.id, "2026-08")
    assert extrato.total_lancamentos() == 2
    assert extrato.saldo_final() == 2850.0


def test_exportar_usa_o_exportador_do_formato(gerar_extrato, conta) -> None:
    exportador = ExportadorQueGrava()
    fabrica = FabricaExportadorFake(exportador)
    destino = ExportarExtrato(gerar_extrato, fabrica).executar(conta.id, "2026-08", FormatoRelatorio.HTML, "saida.html")
    assert destino == "saida.html"
    assert fabrica.formatos == [FormatoRelatorio.HTML]
    assert exportador.recebido[0].total_lancamentos() == 2


def test_simular_poupanca_e_cdb() -> None:
    simular = SimularAplicacao(CriadorEstrategiaRendimento())
    poupanca = simular.executar("P", 1000.0, 12, ModalidadeRendimento.POUPANCA, 0.01)
    cdb = simular.executar("C", 1000.0, 12, ModalidadeRendimento.CDB, 0.01)
    assert poupanca.valor_final == pytest.approx(1120.0)
    assert cdb.valor_final > poupanca.valor_final
    assert cdb.rendimento == pytest.approx(cdb.valor_final - 1000.0)


def test_simular_valor_invalido() -> None:
    with pytest.raises(ValueError):
        SimularAplicacao(CriadorEstrategiaRendimento()).executar("X", 0, 12, ModalidadeRendimento.CDB, 0.01)
