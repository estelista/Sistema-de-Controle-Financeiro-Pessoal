from datetime import date

from financeiro.aplicacao.portas import BarramentoEventos, UnidadeDeTrabalho
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.categorizacao import RegraCategorizacao
from financeiro.dominio.eventos import LancamentoRecategorizado, LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.periodo import periodo_de
from financeiro.dominio.repositorios import RepositorioContas, RepositorioFechamentos, RepositorioLancamentos


class RegistrarLancamento:

    def __init__(
        self,
        contas: RepositorioContas,
        lancamentos: RepositorioLancamentos,
        fechamentos: RepositorioFechamentos,
        unidade_de_trabalho: UnidadeDeTrabalho,
        barramento: BarramentoEventos,
        categorizador: RegraCategorizacao,
    ) -> None:
        self._contas = contas
        self._lancamentos = lancamentos
        self._fechamentos = fechamentos
        self._unidade_de_trabalho = unidade_de_trabalho
        self._barramento = barramento
        self._categorizador = categorizador

    def executar(
        self,
        conta_id: int,
        descricao: str,
        valor: float,
        data: date,
        tipo: str,
        categoria: str | None = None,
    ) -> Lancamento:
        with self._unidade_de_trabalho:
            conta = self._contas.obter(conta_id)
            fechamento = self._fechamentos.obter_por_periodo(conta_id, periodo_de(data))
            if fechamento is not None:
                fechamento.garantir_aberto()
            if categoria:
                categoria_escolhida = Categoria(categoria)
            else:
                categoria_escolhida = self._categorizador.categorizar(descricao, tipo)
            lancamento = Lancamento(descricao, valor, data, categoria_escolhida, tipo, conta_id)
            conta.aplicar(lancamento)
            self._lancamentos.adicionar(lancamento)
            self._contas.atualizar(conta)
            self._unidade_de_trabalho.confirmar()
        self._barramento.publicar(
            LancamentoRegistrado(
                lancamento_id=lancamento.id,
                conta_id=conta_id,
                tipo=lancamento.tipo,
                valor=lancamento.valor,
                categoria=lancamento.categoria.nome,
                saldo_apos=conta.saldo,
            )
        )
        return lancamento


class RecategorizarLancamento:

    def __init__(
        self,
        lancamentos: RepositorioLancamentos,
        fechamentos: RepositorioFechamentos,
        unidade_de_trabalho: UnidadeDeTrabalho,
        barramento: BarramentoEventos,
    ) -> None:
        self._lancamentos = lancamentos
        self._fechamentos = fechamentos
        self._unidade_de_trabalho = unidade_de_trabalho
        self._barramento = barramento

    def executar(self, lancamento_id: int, nova_categoria: str) -> Lancamento:
        with self._unidade_de_trabalho:
            lancamento = self._lancamentos.obter(lancamento_id)
            fechamento = self._fechamentos.obter_por_periodo(lancamento.conta_id, lancamento.periodo)
            if fechamento is not None:
                fechamento.garantir_aberto()
            anterior = lancamento.categoria
            lancamento.recategorizar(Categoria(nova_categoria))
            self._lancamentos.atualizar(lancamento)
            self._unidade_de_trabalho.confirmar()
        self._barramento.publicar(
            LancamentoRecategorizado(lancamento.id, lancamento.conta_id, anterior.nome, lancamento.categoria.nome)
        )
        return lancamento


class ListarLancamentos:

    def __init__(self, contas: RepositorioContas, lancamentos: RepositorioLancamentos) -> None:
        self._contas = contas
        self._lancamentos = lancamentos

    def executar(self, conta_id: int, periodo: str | None = None) -> list[Lancamento]:
        self._contas.obter(conta_id)
        if periodo is None:
            return self._lancamentos.listar_por_conta(conta_id)
        return self._lancamentos.listar_por_periodo(conta_id, periodo)
