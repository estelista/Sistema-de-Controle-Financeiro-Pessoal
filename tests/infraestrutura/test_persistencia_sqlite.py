import sqlite3
from datetime import date

import pytest

from financeiro.composicao import montar_sistema
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import PeriodoFechadoError
from financeiro.dominio.fechamento import StatusFechamento
from financeiro.dominio.lancamento import Lancamento
from financeiro.infraestrutura.conexao_sqlite import abrir_conexao
from financeiro.infraestrutura.repositorios_sqlite import (
    RepositorioContasSQLite,
    RepositorioFechamentosSQLite,
    RepositorioLancamentosSQLite,
)
from financeiro.infraestrutura.unidade_de_trabalho import UnidadeDeTrabalhoSQLite


def test_dados_sobrevivem_ao_reinicio_com_arquivo_real(tmp_path) -> None:
    caminho = str(tmp_path / "financeiro.db")

    conexao = abrir_conexao(caminho)
    with UnidadeDeTrabalhoSQLite(conexao) as unidade:
        conta = RepositorioContasSQLite(conexao).adicionar(Conta("Carteira", 300.0))
        RepositorioLancamentosSQLite(conexao).adicionar(
            Lancamento("Mercado", 50.0, date(2026, 8, 3), Categoria("Alimentacao"), "debito", conta.id)
        )
        unidade.confirmar()
    conexao.close()

    reaberta = abrir_conexao(caminho)
    contas = RepositorioContasSQLite(reaberta)
    lancamentos = RepositorioLancamentosSQLite(reaberta)
    assert contas.obter(conta.id).saldo == 300.0
    [lancamento] = lancamentos.listar_por_conta(conta.id)
    assert (lancamento.descricao, lancamento.data, lancamento.categoria) == (
        "Mercado",
        date(2026, 8, 3),
        Categoria("Alimentacao"),
    )
    reaberta.close()


def test_sistema_inteiro_sobrevive_ao_reinicio(tmp_path) -> None:
    caminho = str(tmp_path / "financeiro.db")
    mensagens: list[str] = []

    primeiro = montar_sistema("sqlite", caminho, saida=mensagens.append)
    conta = primeiro.abrir_conta.executar("Carteira", 1000.0)
    primeiro.registrar_lancamento.executar(conta.id, "Mercado", 100.0, date(2026, 8, 3), "debito")
    primeiro.fechar_periodo.executar(conta.id, "2026-08")
    primeiro.encerrar()

    segundo = montar_sistema("sqlite", caminho, saida=mensagens.append)
    assert segundo.consultar_conta.executar(conta.id).saldo == 900.0
    assert segundo.consultar_periodo.executar(conta.id, "2026-08").status == StatusFechamento.FECHADO
    with pytest.raises(PeriodoFechadoError):
        segundo.registrar_lancamento.executar(conta.id, "Padaria", 10.0, date(2026, 8, 20), "debito")
    assert segundo.consultar_conta.executar(conta.id).saldo == 900.0
    segundo.encerrar()


def test_transacao_nao_confirmada_nao_chega_ao_arquivo(tmp_path) -> None:
    caminho = str(tmp_path / "financeiro.db")
    conexao = abrir_conexao(caminho)
    with UnidadeDeTrabalhoSQLite(conexao):
        RepositorioContasSQLite(conexao).adicionar(Conta("Carteira"))
    conexao.close()

    reaberta = abrir_conexao(caminho)
    assert RepositorioContasSQLite(reaberta).listar() == []
    reaberta.close()


def test_sqlite_recusa_lancamento_de_conta_inexistente() -> None:
    conexao = abrir_conexao(":memory:")
    lancamento = Lancamento("Mercado", 10.0, date(2026, 8, 1), Categoria("A"), "debito", conta_id=42)
    with pytest.raises(sqlite3.IntegrityError):
        RepositorioLancamentosSQLite(conexao).adicionar(lancamento)
    conexao.close()


def test_unidade_de_trabalho_recusa_transacao_ja_aberta() -> None:
    conexao = abrir_conexao(":memory:")
    RepositorioContasSQLite(conexao).adicionar(Conta("Solta"))
    with pytest.raises(RuntimeError):
        with UnidadeDeTrabalhoSQLite(conexao):
            pass
    conexao.close()


def test_esquema_pode_ser_criado_de_novo_sem_apagar_dados(tmp_path) -> None:
    caminho = str(tmp_path / "financeiro.db")
    conexao = abrir_conexao(caminho)
    RepositorioContasSQLite(conexao).adicionar(Conta("Carteira"))
    conexao.commit()
    conexao.close()

    reaberta = abrir_conexao(caminho)
    lancamentos = RepositorioLancamentosSQLite(reaberta)
    assert len(RepositorioContasSQLite(reaberta).listar()) == 1
    assert RepositorioFechamentosSQLite(reaberta, lancamentos).listar() == []
    reaberta.close()
