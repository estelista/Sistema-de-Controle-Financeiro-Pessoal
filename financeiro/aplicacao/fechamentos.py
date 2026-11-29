from financeiro.aplicacao.portas import BarramentoEventos, UnidadeDeTrabalho
from financeiro.dominio.erros import FechamentoNaoEncontradoError
from financeiro.dominio.eventos import PeriodoFechado, PeriodoReaberto
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.periodo import validar_periodo
from financeiro.dominio.repositorios import RepositorioContas, RepositorioFechamentos, RepositorioLancamentos


class FecharPeriodo:

    def __init__(
        self,
        contas: RepositorioContas,
        lancamentos: RepositorioLancamentos,
        fechamentos: RepositorioFechamentos,
        unidade_de_trabalho: UnidadeDeTrabalho,
        barramento: BarramentoEventos,
    ) -> None:
        self._contas = contas
        self._lancamentos = lancamentos
        self._fechamentos = fechamentos
        self._unidade_de_trabalho = unidade_de_trabalho
        self._barramento = barramento

    def executar(self, conta_id: int, periodo: str) -> Fechamento:
        validar_periodo(periodo)
        with self._unidade_de_trabalho:
            self._contas.obter(conta_id)
            fechamento = self._fechamentos.obter_por_periodo(conta_id, periodo)
            if fechamento is None:
                fechamento = Fechamento(periodo, self._lancamentos.listar_por_periodo(conta_id, periodo), conta_id)
                fechamento.fechar()
                self._fechamentos.adicionar(fechamento)
            else:
                fechamento.fechar()
                self._fechamentos.atualizar(fechamento)
            self._unidade_de_trabalho.confirmar()
        self._barramento.publicar(PeriodoFechado(fechamento.id, conta_id, periodo, fechamento.saldo()))
        return fechamento


class ReabrirPeriodo:

    def __init__(
        self,
        fechamentos: RepositorioFechamentos,
        unidade_de_trabalho: UnidadeDeTrabalho,
        barramento: BarramentoEventos,
    ) -> None:
        self._fechamentos = fechamentos
        self._unidade_de_trabalho = unidade_de_trabalho
        self._barramento = barramento

    def executar(self, conta_id: int, periodo: str) -> Fechamento:
        with self._unidade_de_trabalho:
            fechamento = self._fechamentos.obter_por_periodo(conta_id, periodo)
            if fechamento is None:
                raise FechamentoNaoEncontradoError(f"do periodo {periodo} da conta {conta_id}")
            fechamento.reabrir()
            self._fechamentos.atualizar(fechamento)
            self._unidade_de_trabalho.confirmar()
        self._barramento.publicar(PeriodoReaberto(fechamento.id, conta_id, periodo))
        return fechamento


class ConsultarPeriodo:

    def __init__(
        self,
        contas: RepositorioContas,
        lancamentos: RepositorioLancamentos,
        fechamentos: RepositorioFechamentos,
    ) -> None:
        self._contas = contas
        self._lancamentos = lancamentos
        self._fechamentos = fechamentos

    def executar(self, conta_id: int, periodo: str) -> Fechamento:
        validar_periodo(periodo)
        self._contas.obter(conta_id)
        fechamento = self._fechamentos.obter_por_periodo(conta_id, periodo)
        if fechamento is not None:
            return fechamento
        return Fechamento(periodo, self._lancamentos.listar_por_periodo(conta_id, periodo), conta_id)
