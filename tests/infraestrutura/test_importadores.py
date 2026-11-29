from datetime import date

import pytest

from financeiro.aplicacao.portas import BancoOrigem, LinhaExtrato
from financeiro.infraestrutura.importadores import CriadorImportador, ImportadorBancoAlfa, ImportadorBancoBeta


class TestImportadorBancoAlfa:

    def test_valor_negativo_vira_debito(self) -> None:
        [linha] = ImportadorBancoAlfa().importar(["2026-08-01;Mercado;-150.0"])
        assert linha == LinhaExtrato("Mercado", 150.0, date(2026, 8, 1), "debito")

    def test_valor_positivo_vira_credito(self) -> None:
        [linha] = ImportadorBancoAlfa().importar(["2026-08-05;Salario;3000.0"])
        assert linha.tipo == "credito"

    def test_ignora_linhas_em_branco(self) -> None:
        assert len(ImportadorBancoAlfa().importar(["2026-08-01;Mercado;-150.0", "", "  "])) == 1

    def test_linha_malformada_informa_o_numero(self) -> None:
        with pytest.raises(ValueError, match="Linha 2"):
            ImportadorBancoAlfa().importar(["2026-08-01;Mercado;-150.0", "2026-08-02;sem valor"])


class TestImportadorBancoBeta:

    def test_tipo_d_vira_debito(self) -> None:
        [linha] = ImportadorBancoBeta().importar(["Mercado,2026-08-01,D,150.0"])
        assert linha == LinhaExtrato("Mercado", 150.0, date(2026, 8, 1), "debito")

    def test_tipo_c_vira_credito(self) -> None:
        [linha] = ImportadorBancoBeta().importar(["Salario,2026-08-05,c,3000.0"])
        assert linha.tipo == "credito"

    def test_tipo_desconhecido_lanca_erro(self) -> None:
        with pytest.raises(ValueError, match="tipo desconhecido"):
            ImportadorBancoBeta().importar(["Mercado,2026-08-01,X,150.0"])

    def test_data_invalida_lanca_erro(self) -> None:
        with pytest.raises(ValueError, match="Linha 1"):
            ImportadorBancoBeta().importar(["Mercado,01/08/2026,D,150.0"])


class TestCriadorImportador:

    def test_cria_importador_alfa(self) -> None:
        assert isinstance(CriadorImportador().criar(BancoOrigem.ALFA), ImportadorBancoAlfa)

    def test_cria_importador_beta(self) -> None:
        assert isinstance(CriadorImportador().criar(BancoOrigem.BETA), ImportadorBancoBeta)

    def test_banco_desconhecido_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            CriadorImportador().criar("alfa")
