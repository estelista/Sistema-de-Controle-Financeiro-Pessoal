from financeiro.aplicacao.fechamentos import ConsultarPeriodo
from financeiro.aplicacao.portas import FabricaExportador, FormatoRelatorio
from financeiro.dominio.extrato import Extrato


class GerarExtrato:

    def __init__(self, consultar_periodo: ConsultarPeriodo) -> None:
        self._consultar_periodo = consultar_periodo

    def executar(self, conta_id: int, periodo: str) -> Extrato:
        fechamento = self._consultar_periodo.executar(conta_id, periodo)
        return Extrato(periodo, [fechamento])


class ExportarExtrato:

    def __init__(self, gerar_extrato: GerarExtrato, fabrica_exportador: FabricaExportador) -> None:
        self._gerar_extrato = gerar_extrato
        self._fabrica_exportador = fabrica_exportador

    def executar(self, conta_id: int, periodo: str, formato: FormatoRelatorio, caminho_saida: str) -> str:
        extrato = self._gerar_extrato.executar(conta_id, periodo)
        return self._fabrica_exportador.criar(formato).exportar(extrato, caminho_saida)
