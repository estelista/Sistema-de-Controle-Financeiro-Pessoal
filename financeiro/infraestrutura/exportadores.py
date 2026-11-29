from abc import abstractmethod

from financeiro.aplicacao.portas import ExportadorRelatorio, FabricaExportador, FormatoRelatorio
from financeiro.dominio.extrato import Extrato


class ExportadorEmArquivo(ExportadorRelatorio):

    def exportar(self, extrato: Extrato, caminho_saida: str) -> str:
        cabecalho = self._montar_cabecalho(extrato)
        corpo = self._montar_corpo(extrato)
        rodape = self._montar_rodape()
        documento = self.criar_documento(cabecalho, corpo, rodape)
        self._salvar(documento, caminho_saida)
        return caminho_saida

    def _montar_cabecalho(self, extrato: Extrato) -> str:
        return f"Extrato - {extrato.periodo}"

    def _montar_corpo(self, extrato: Extrato) -> list[tuple[str, str]]:
        return [
            ("Lancamentos", str(extrato.total_lancamentos())),
            ("Debitos", f"R$ {extrato.total_debitos():.2f}"),
            ("Creditos", f"R$ {extrato.total_creditos():.2f}"),
            ("Saldo final", f"R$ {extrato.saldo_final():.2f}"),
        ]

    def _montar_rodape(self) -> str:
        return "Gerado automaticamente"

    @abstractmethod
    def criar_documento(self, cabecalho: str, corpo: list[tuple[str, str]], rodape: str) -> str:
        ...

    def _salvar(self, documento: str, caminho_saida: str) -> None:
        with open(caminho_saida, "w", encoding="utf-8") as arquivo:
            arquivo.write(documento)


class ExportadorCSV(ExportadorEmArquivo):

    def criar_documento(self, cabecalho: str, corpo: list[tuple[str, str]], rodape: str) -> str:
        linhas = [cabecalho] + [f"{label},{valor}" for label, valor in corpo] + [rodape]
        return "\n".join(linhas)


class ExportadorHTML(ExportadorEmArquivo):

    def criar_documento(self, cabecalho: str, corpo: list[tuple[str, str]], rodape: str) -> str:
        linhas_tabela = "".join(f"<tr><td>{label}</td><td>{valor}</td></tr>" for label, valor in corpo)
        return f"<html><body><h1>{cabecalho}</h1><table>{linhas_tabela}</table><p>{rodape}</p></body></html>"


class ExportadorPDF(ExportadorEmArquivo):

    def criar_documento(self, cabecalho: str, corpo: list[tuple[str, str]], rodape: str) -> str:
        linhas = [cabecalho, "=" * len(cabecalho)]
        linhas += [f"{label}: {valor}" for label, valor in corpo]
        linhas.append("-" * 20)
        linhas.append(rodape)
        return "\n".join(linhas)


class CriadorExportador(FabricaExportador):

    def criar(self, formato: FormatoRelatorio) -> ExportadorRelatorio:
        if formato == FormatoRelatorio.CSV:
            return ExportadorCSV()
        if formato == FormatoRelatorio.HTML:
            return ExportadorHTML()
        if formato == FormatoRelatorio.PDF:
            return ExportadorPDF()
        raise ValueError(f"Formato de relatorio desconhecido: {formato}")
