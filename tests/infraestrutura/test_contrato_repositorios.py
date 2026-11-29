from datetime import date

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import (
    ContaJaExisteError,
    ContaNaoEncontradaError,
    FechamentoNaoEncontradoError,
    LancamentoNaoEncontradoError,
)
from financeiro.dominio.fechamento import Fechamento, StatusFechamento
from financeiro.dominio.lancamento import Lancamento


def _lancamento(conta_id: int, descricao: str = "Mercado", data: date = date(2026, 8, 10), tipo: str = "debito") -> Lancamento:
    return Lancamento(descricao, 100.0, data, Categoria("Alimentacao"), tipo, conta_id)


def _conta_salva(armazenamento, nome: str = "Carteira", saldo: float = 500.0) -> Conta:
    return armazenamento.contas.adicionar(Conta(nome, saldo))


class TestContratoRepositorioContas:

    def test_adicionar_atribui_id(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        assert conta.id is not None

    def test_obter_devolve_os_mesmos_dados(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        obtida = armazenamento.contas.obter(conta.id)
        assert (obtida.id, obtida.nome, obtida.saldo) == (conta.id, "Carteira", 500.0)

    def test_obter_inexistente_lanca_erro_do_dominio(self, armazenamento) -> None:
        with pytest.raises(ContaNaoEncontradaError):
            armazenamento.contas.obter(999)

    def test_listar_em_ordem_de_criacao(self, armazenamento) -> None:
        _conta_salva(armazenamento, "Carteira")
        _conta_salva(armazenamento, "Poupanca")
        assert [c.nome for c in armazenamento.contas.listar()] == ["Carteira", "Poupanca"]

    def test_listar_vazio(self, armazenamento) -> None:
        assert armazenamento.contas.listar() == []

    def test_atualizar_grava_o_novo_saldo(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        conta.debitar(200.0)
        armazenamento.contas.atualizar(conta)
        assert armazenamento.contas.obter(conta.id).saldo == 300.0

    def test_alterar_sem_atualizar_nao_muda_o_que_esta_guardado(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        obtida = armazenamento.contas.obter(conta.id)
        obtida.debitar(200.0)
        assert armazenamento.contas.obter(conta.id).saldo == 500.0

    def test_atualizar_inexistente_lanca_erro(self, armazenamento) -> None:
        conta = Conta.reconstituir(999, "Fantasma", 0.0)
        with pytest.raises(ContaNaoEncontradaError):
            armazenamento.contas.atualizar(conta)

    def test_adicionar_conta_ja_salva_e_recusado(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        with pytest.raises(ValueError):
            armazenamento.contas.adicionar(conta)

    def test_nome_repetido_lanca_erro_do_dominio(self, armazenamento) -> None:
        _conta_salva(armazenamento, "Carteira")
        with pytest.raises(ContaJaExisteError):
            armazenamento.contas.adicionar(Conta("Carteira"))

    def test_buscar_por_nome(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento, "Carteira")
        assert armazenamento.contas.buscar_por_nome("Carteira").id == conta.id
        assert armazenamento.contas.buscar_por_nome("Nao existe") is None


class TestContratoRepositorioLancamentos:

    def test_adicionar_e_obter_preserva_tipos(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        salvo = armazenamento.lancamentos.adicionar(_lancamento(conta.id))
        obtido = armazenamento.lancamentos.obter(salvo.id)
        assert obtido.id == salvo.id
        assert obtido.data == date(2026, 8, 10)
        assert isinstance(obtido.data, date)
        assert obtido.categoria == Categoria("Alimentacao")
        assert obtido.valor == 100.0
        assert obtido.eh_debito()
        assert obtido.conta_id == conta.id

    def test_obter_inexistente_lanca_erro_do_dominio(self, armazenamento) -> None:
        with pytest.raises(LancamentoNaoEncontradoError):
            armazenamento.lancamentos.obter(999)

    def test_lancamento_sem_conta_e_recusado(self, armazenamento) -> None:
        lancamento = Lancamento("Mercado", 10.0, date(2026, 8, 1), Categoria("A"), "debito")
        with pytest.raises(ValueError):
            armazenamento.lancamentos.adicionar(lancamento)

    def test_listar_por_conta_separa_as_contas(self, armazenamento) -> None:
        carteira = _conta_salva(armazenamento, "Carteira")
        poupanca = _conta_salva(armazenamento, "Poupanca")
        armazenamento.lancamentos.adicionar(_lancamento(carteira.id, "A"))
        armazenamento.lancamentos.adicionar(_lancamento(poupanca.id, "B"))
        assert [l.descricao for l in armazenamento.lancamentos.listar_por_conta(carteira.id)] == ["A"]

    def test_listar_por_periodo_filtra_o_mes(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        armazenamento.lancamentos.adicionar(_lancamento(conta.id, "Julho", date(2026, 7, 31)))
        armazenamento.lancamentos.adicionar(_lancamento(conta.id, "Agosto", date(2026, 8, 1)))
        armazenamento.lancamentos.adicionar(_lancamento(conta.id, "Setembro", date(2026, 9, 1)))
        resultado = armazenamento.lancamentos.listar_por_periodo(conta.id, "2026-08")
        assert [l.descricao for l in resultado] == ["Agosto"]

    def test_listagem_ordenada_por_data(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        armazenamento.lancamentos.adicionar(_lancamento(conta.id, "Depois", date(2026, 8, 20)))
        armazenamento.lancamentos.adicionar(_lancamento(conta.id, "Antes", date(2026, 8, 5)))
        assert [l.descricao for l in armazenamento.lancamentos.listar()] == ["Antes", "Depois"]

    def test_atualizar_categoria(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        salvo = armazenamento.lancamentos.adicionar(_lancamento(conta.id))
        salvo.recategorizar(Categoria("Lazer"))
        armazenamento.lancamentos.atualizar(salvo)
        assert armazenamento.lancamentos.obter(salvo.id).categoria == Categoria("Lazer")

    def test_recategorizar_sem_atualizar_nao_muda_o_guardado(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        salvo = armazenamento.lancamentos.adicionar(_lancamento(conta.id))
        armazenamento.lancamentos.obter(salvo.id).recategorizar(Categoria("Lazer"))
        assert armazenamento.lancamentos.obter(salvo.id).categoria == Categoria("Alimentacao")

    def test_atualizar_inexistente_lanca_erro(self, armazenamento) -> None:
        fantasma = Lancamento.reconstituir(999, "X", 1.0, date(2026, 8, 1), Categoria("A"), "debito", 1)
        with pytest.raises(LancamentoNaoEncontradoError):
            armazenamento.lancamentos.atualizar(fantasma)


class TestContratoRepositorioFechamentos:

    def test_adicionar_e_obter_por_periodo(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        armazenamento.lancamentos.adicionar(_lancamento(conta.id))
        fechamento = Fechamento("2026-08", armazenamento.lancamentos.listar_por_periodo(conta.id, "2026-08"), conta.id)
        fechamento.fechar()
        armazenamento.fechamentos.adicionar(fechamento)

        obtido = armazenamento.fechamentos.obter_por_periodo(conta.id, "2026-08")
        assert obtido.id == fechamento.id
        assert obtido.status == StatusFechamento.FECHADO
        assert obtido.quantidade_lancamentos() == 1

    def test_obter_por_periodo_sem_fechamento_devolve_none(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        assert armazenamento.fechamentos.obter_por_periodo(conta.id, "2026-08") is None

    def test_obter_inexistente_lanca_erro_do_dominio(self, armazenamento) -> None:
        with pytest.raises(FechamentoNaoEncontradoError):
            armazenamento.fechamentos.obter(999)

    def test_atualizar_grava_a_transicao(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        fechamento = Fechamento("2026-08", [], conta.id)
        fechamento.fechar()
        armazenamento.fechamentos.adicionar(fechamento)
        fechamento.reabrir()
        armazenamento.fechamentos.atualizar(fechamento)
        assert armazenamento.fechamentos.obter(fechamento.id).status == StatusFechamento.ABERTO

    def test_reabrir_sem_atualizar_nao_muda_o_guardado(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        fechamento = Fechamento("2026-08", [], conta.id)
        fechamento.fechar()
        armazenamento.fechamentos.adicionar(fechamento)
        armazenamento.fechamentos.obter(fechamento.id).reabrir()
        assert armazenamento.fechamentos.obter(fechamento.id).status == StatusFechamento.FECHADO

    def test_lancamentos_do_fechamento_refletem_o_que_esta_salvo(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        fechamento = armazenamento.fechamentos.adicionar(Fechamento("2026-08", [], conta.id))
        armazenamento.lancamentos.adicionar(_lancamento(conta.id))
        assert armazenamento.fechamentos.obter(fechamento.id).quantidade_lancamentos() == 1

    def test_dois_fechamentos_do_mesmo_periodo_sao_recusados(self, armazenamento) -> None:
        conta = _conta_salva(armazenamento)
        armazenamento.fechamentos.adicionar(Fechamento("2026-08", [], conta.id))
        with pytest.raises(ValueError):
            armazenamento.fechamentos.adicionar(Fechamento("2026-08", [], conta.id))


class TestContratoUnidadeDeTrabalho:

    def test_confirmar_mantem_as_alteracoes(self, armazenamento) -> None:
        with armazenamento.unidade_de_trabalho:
            conta = _conta_salva(armazenamento)
            armazenamento.unidade_de_trabalho.confirmar()
        assert armazenamento.contas.obter(conta.id).nome == "Carteira"

    def test_erro_no_meio_desfaz_tudo(self, armazenamento) -> None:
        with armazenamento.unidade_de_trabalho:
            conta = _conta_salva(armazenamento)
            armazenamento.unidade_de_trabalho.confirmar()

        with pytest.raises(RuntimeError):
            with armazenamento.unidade_de_trabalho:
                obtida = armazenamento.contas.obter(conta.id)
                obtida.debitar(100.0)
                armazenamento.contas.atualizar(obtida)
                armazenamento.lancamentos.adicionar(_lancamento(conta.id))
                raise RuntimeError("falha simulada antes de confirmar")

        assert armazenamento.contas.obter(conta.id).saldo == 500.0
        assert armazenamento.lancamentos.listar_por_conta(conta.id) == []

    def test_sair_sem_confirmar_desfaz(self, armazenamento) -> None:
        with armazenamento.unidade_de_trabalho:
            _conta_salva(armazenamento)
        assert armazenamento.contas.listar() == []

    def test_ids_nao_pulam_depois_de_desfazer(self, armazenamento) -> None:
        with armazenamento.unidade_de_trabalho:
            _conta_salva(armazenamento, "Descartada")
        with armazenamento.unidade_de_trabalho:
            conta = _conta_salva(armazenamento, "Carteira")
            armazenamento.unidade_de_trabalho.confirmar()
        assert conta.id == 1
