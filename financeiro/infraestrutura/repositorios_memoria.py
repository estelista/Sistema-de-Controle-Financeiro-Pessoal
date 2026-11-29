from copy import deepcopy
from typing import Any

from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import (
    ContaJaExisteError,
    ContaNaoEncontradaError,
    FechamentoNaoEncontradoError,
    LancamentoNaoEncontradoError,
)
from financeiro.dominio.fechamento import Fechamento, StatusFechamento
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorios import RepositorioContas, RepositorioFechamentos, RepositorioLancamentos


class _ArmazemEmMemoria:

    def __init__(self) -> None:
        self._itens: dict[int, Any] = {}
        self._proximo_id = 1

    def capturar_estado(self) -> tuple[dict[int, Any], int]:
        return dict(self._itens), self._proximo_id

    def restaurar_estado(self, estado: tuple[dict[int, Any], int]) -> None:
        itens, proximo_id = estado
        self._itens = dict(itens)
        self._proximo_id = proximo_id

    def _novo_id(self) -> int:
        novo_id = self._proximo_id
        self._proximo_id += 1
        return novo_id


class RepositorioContasEmMemoria(_ArmazemEmMemoria, RepositorioContas):

    def adicionar(self, conta: Conta) -> Conta:
        if conta.id is not None:
            raise ValueError("Conta ja persistida; use atualizar")
        if self.buscar_por_nome(conta.nome) is not None:
            raise ContaJaExisteError(conta.nome)
        conta.atribuir_id(self._novo_id())
        self._itens[conta.id] = deepcopy(conta)
        return conta

    def obter(self, conta_id: int) -> Conta:
        if conta_id not in self._itens:
            raise ContaNaoEncontradaError(conta_id)
        return deepcopy(self._itens[conta_id])

    def listar(self) -> list[Conta]:
        return [deepcopy(self._itens[i]) for i in sorted(self._itens)]

    def atualizar(self, conta: Conta) -> None:
        if conta.id not in self._itens:
            raise ContaNaoEncontradaError(conta.id)
        self._itens[conta.id] = deepcopy(conta)

    def buscar_por_nome(self, nome: str) -> Conta | None:
        for conta in self._itens.values():
            if conta.nome == nome:
                return deepcopy(conta)
        return None


class RepositorioLancamentosEmMemoria(_ArmazemEmMemoria, RepositorioLancamentos):

    def adicionar(self, lancamento: Lancamento) -> Lancamento:
        if lancamento.id is not None:
            raise ValueError("Lancamento ja persistido; use atualizar")
        if lancamento.conta_id is None:
            raise ValueError("Lancamento precisa pertencer a uma conta para ser salvo")
        lancamento.atribuir_id(self._novo_id())
        self._itens[lancamento.id] = deepcopy(lancamento)
        return lancamento

    def obter(self, lancamento_id: int) -> Lancamento:
        if lancamento_id not in self._itens:
            raise LancamentoNaoEncontradoError(lancamento_id)
        return deepcopy(self._itens[lancamento_id])

    def listar(self) -> list[Lancamento]:
        return self._ordenar(self._itens.values())

    def atualizar(self, lancamento: Lancamento) -> None:
        if lancamento.id not in self._itens:
            raise LancamentoNaoEncontradoError(lancamento.id)
        self._itens[lancamento.id] = deepcopy(lancamento)

    def listar_por_conta(self, conta_id: int) -> list[Lancamento]:
        return self._ordenar(l for l in self._itens.values() if l.conta_id == conta_id)

    def listar_por_periodo(self, conta_id: int, periodo: str) -> list[Lancamento]:
        return self._ordenar(
            l for l in self._itens.values() if l.conta_id == conta_id and l.periodo == periodo
        )

    def _ordenar(self, lancamentos) -> list[Lancamento]:
        return [deepcopy(l) for l in sorted(lancamentos, key=lambda l: (l.data, l.id))]


class RepositorioFechamentosEmMemoria(_ArmazemEmMemoria, RepositorioFechamentos):

    def __init__(self, lancamentos: RepositorioLancamentos) -> None:
        super().__init__()
        self._lancamentos = lancamentos

    def adicionar(self, fechamento: Fechamento) -> Fechamento:
        if fechamento.id is not None:
            raise ValueError("Fechamento ja persistido; use atualizar")
        if fechamento.conta_id is None:
            raise ValueError("Fechamento precisa pertencer a uma conta para ser salvo")
        if self.obter_por_periodo(fechamento.conta_id, fechamento.periodo) is not None:
            raise ValueError(f"Ja existe fechamento de {fechamento.periodo} para esta conta")
        fechamento.atribuir_id(self._novo_id())
        self._itens[fechamento.id] = self._registro(fechamento)
        return fechamento

    def obter(self, fechamento_id: int) -> Fechamento:
        if fechamento_id not in self._itens:
            raise FechamentoNaoEncontradoError(str(fechamento_id))
        return self._reconstituir(fechamento_id, self._itens[fechamento_id])

    def listar(self) -> list[Fechamento]:
        return [self._reconstituir(i, self._itens[i]) for i in sorted(self._itens)]

    def atualizar(self, fechamento: Fechamento) -> None:
        if fechamento.id not in self._itens:
            raise FechamentoNaoEncontradoError(str(fechamento.id))
        self._itens[fechamento.id] = self._registro(fechamento)

    def obter_por_periodo(self, conta_id: int, periodo: str) -> Fechamento | None:
        for fechamento_id, registro in self._itens.items():
            if registro[0] == conta_id and registro[1] == periodo:
                return self._reconstituir(fechamento_id, registro)
        return None

    def _registro(self, fechamento: Fechamento) -> tuple[int, str, str]:
        return fechamento.conta_id, fechamento.periodo, fechamento.status.value

    def _reconstituir(self, fechamento_id: int, registro: tuple[int, str, str]) -> Fechamento:
        conta_id, periodo, status = registro
        lancamentos = self._lancamentos.listar_por_periodo(conta_id, periodo)
        return Fechamento.reconstituir(fechamento_id, periodo, lancamentos, conta_id, StatusFechamento(status))
