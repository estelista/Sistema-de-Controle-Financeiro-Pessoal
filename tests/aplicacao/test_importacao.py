from datetime import date

import pytest

from financeiro.aplicacao.importacao import ImportarExtrato
from financeiro.aplicacao.portas import BancoOrigem, FabricaImportador, Importador, LinhaExtrato
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import PeriodoFechadoError
from financeiro.dominio.eventos import ExtratoImportado
from financeiro.dominio.fechamento import Fechamento
from financeiro.infraestrutura.importadores import CriadorImportador


class ImportadorFake(Importador):

    def __init__(self, linhas: list[LinhaExtrato]) -> None:
        self._linhas = linhas
        self.recebeu: list[str] | None = None

    def importar(self, linhas: list[str]) -> list[LinhaExtrato]:
        self.recebeu = linhas
        return self._linhas


class FabricaFake(FabricaImportador):

    def __init__(self, importador: Importador) -> None:
        self._importador = importador
        self.bancos: list[BancoOrigem] = []

    def criar(self, banco: BancoOrigem) -> Importador:
        self.bancos.append(banco)
        return self._importador


def _importar(ambiente, fabrica: FabricaImportador) -> ImportarExtrato:
    return ImportarExtrato(
        ambiente.contas,
        ambiente.lancamentos,
        ambiente.fechamentos,
        ambiente.unidade_de_trabalho,
        ambiente.barramento,
        fabrica,
        ambiente.categorizador,
    )


@pytest.fixture
def conta(ambiente) -> Conta:
    return ambiente.contas.adicionar(Conta("Carteira", 1000.0))


def test_importa_categoriza_e_aplica_na_conta(ambiente, conta) -> None:
    linhas = ["2026-08-01;Mercado;-150.0", "2026-08-05;Salario;3000.0", "2026-08-07;Livraria;-50.0"]
    lancamentos = _importar(ambiente, CriadorImportador()).executar(conta.id, BancoOrigem.ALFA, linhas)

    assert [l.categoria for l in lancamentos] == [Categoria("Alimentacao"), Categoria("Receitas"), Categoria("Importado")]
    assert ambiente.contas.obter(conta.id).saldo == 1000.0 - 150.0 + 3000.0 - 50.0
    assert len(ambiente.lancamentos.listar_por_conta(conta.id)) == 3


def test_anuncia_cada_lancamento_e_depois_a_importacao(ambiente, conta) -> None:
    linhas = ["2026-08-01;Mercado;-150.0", "2026-08-05;Salario;3000.0"]
    _importar(ambiente, CriadorImportador()).executar(conta.id, BancoOrigem.ALFA, linhas)

    assert ambiente.barramento.tipos() == ["LancamentoRegistrado", "LancamentoRegistrado", "ExtratoImportado"]
    assert [e.saldo_apos for e in ambiente.barramento.publicados[:2]] == [850.0, 3850.0]
    assert ambiente.barramento.publicados[-1] == ExtratoImportado(conta.id, "alfa", 2)


def test_importador_vem_da_fabrica_injetada(ambiente, conta) -> None:
    importador = ImportadorFake([LinhaExtrato("Mercado", 10.0, date(2026, 8, 1), "debito")])
    fabrica = FabricaFake(importador)
    _importar(ambiente, fabrica).executar(conta.id, BancoOrigem.BETA, ["linha qualquer"])
    assert fabrica.bancos == [BancoOrigem.BETA]
    assert importador.recebeu == ["linha qualquer"]
    assert ambiente.contas.obter(conta.id).saldo == 990.0


def test_uma_linha_em_periodo_fechado_desfaz_a_importacao_inteira(ambiente, conta) -> None:
    fechamento = Fechamento("2026-07", [], conta.id)
    fechamento.fechar()
    ambiente.fechamentos.adicionar(fechamento)
    linhas = ["2026-08-01;Mercado;-150.0", "2026-07-30;Padaria;-20.0"]

    with pytest.raises(PeriodoFechadoError):
        _importar(ambiente, CriadorImportador()).executar(conta.id, BancoOrigem.ALFA, linhas)

    assert ambiente.lancamentos.listar() == []
    assert ambiente.contas.obter(conta.id).saldo == 1000.0
    assert ambiente.barramento.publicados == []


def test_arquivo_malformado_nao_salva_nada(ambiente, conta) -> None:
    with pytest.raises(ValueError):
        _importar(ambiente, CriadorImportador()).executar(conta.id, BancoOrigem.ALFA, ["2026-08-01;Mercado;-150.0", "lixo"])
    assert ambiente.lancamentos.listar() == []
    assert ambiente.barramento.publicados == []


def test_extrato_vazio_anuncia_zero(ambiente, conta) -> None:
    assert _importar(ambiente, CriadorImportador()).executar(conta.id, BancoOrigem.ALFA, []) == []
    assert ambiente.barramento.publicados == [ExtratoImportado(conta.id, "alfa", 0)]
