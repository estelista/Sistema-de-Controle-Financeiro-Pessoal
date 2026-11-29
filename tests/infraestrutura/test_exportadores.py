from datetime import date

import pytest

from financeiro.aplicacao.portas import FormatoRelatorio
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento
from financeiro.infraestrutura.exportadores import CriadorExportador, ExportadorCSV, ExportadorHTML, ExportadorPDF


@pytest.fixture
def extrato() -> Extrato:
    cat = Categoria("Alimentacao")
    debito = Lancamento("Mercado", 150.0, date(2026, 8, 1), cat, "debito")
    credito = Lancamento("Salario", 3000.0, date(2026, 8, 5), cat, "credito")
    return Extrato("2026-08", [Fechamento("2026-08", [debito, credito])])


class TestExportadorRelatorio:

    def test_exportador_csv_gera_linhas_separadas_por_virgula(self, extrato, tmp_path) -> None:
        caminho = tmp_path / "extrato.csv"
        ExportadorCSV().exportar(extrato, str(caminho))
        conteudo = caminho.read_text(encoding="utf-8")
        assert "Lancamentos,2" in conteudo
        assert "2026-08" in conteudo

    def test_exportador_html_gera_tabela(self, extrato, tmp_path) -> None:
        caminho = tmp_path / "extrato.html"
        ExportadorHTML().exportar(extrato, str(caminho))
        conteudo = caminho.read_text(encoding="utf-8")
        assert "<table>" in conteudo
        assert "<html>" in conteudo

    def test_exportador_pdf_gera_texto_formatado(self, extrato, tmp_path) -> None:
        caminho = tmp_path / "extrato.txt"
        ExportadorPDF().exportar(extrato, str(caminho))
        assert "Gerado automaticamente" in caminho.read_text(encoding="utf-8")

    def test_exportar_devolve_o_caminho_do_arquivo(self, extrato, tmp_path) -> None:
        caminho = str(tmp_path / "extrato.csv")
        assert ExportadorCSV().exportar(extrato, caminho) == caminho


class TestCriadorExportador:

    @pytest.mark.parametrize(
        "formato, classe",
        [
            (FormatoRelatorio.CSV, ExportadorCSV),
            (FormatoRelatorio.HTML, ExportadorHTML),
            (FormatoRelatorio.PDF, ExportadorPDF),
        ],
    )
    def test_cria_o_exportador_do_formato(self, formato, classe) -> None:
        assert isinstance(CriadorExportador().criar(formato), classe)

    def test_formato_desconhecido_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            CriadorExportador().criar("docx")
