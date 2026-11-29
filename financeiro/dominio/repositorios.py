from abc import ABC, abstractmethod

from financeiro.dominio.conta import Conta
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento


class RepositorioContas(ABC):

    @abstractmethod
    def adicionar(self, conta: Conta) -> Conta:
        ...

    @abstractmethod
    def obter(self, conta_id: int) -> Conta:
        ...

    @abstractmethod
    def listar(self) -> list[Conta]:
        ...

    @abstractmethod
    def atualizar(self, conta: Conta) -> None:
        ...

    @abstractmethod
    def buscar_por_nome(self, nome: str) -> Conta | None:
        ...


class RepositorioLancamentos(ABC):

    @abstractmethod
    def adicionar(self, lancamento: Lancamento) -> Lancamento:
        ...

    @abstractmethod
    def obter(self, lancamento_id: int) -> Lancamento:
        ...

    @abstractmethod
    def listar(self) -> list[Lancamento]:
        ...

    @abstractmethod
    def atualizar(self, lancamento: Lancamento) -> None:
        ...

    @abstractmethod
    def listar_por_conta(self, conta_id: int) -> list[Lancamento]:
        ...

    @abstractmethod
    def listar_por_periodo(self, conta_id: int, periodo: str) -> list[Lancamento]:
        ...


class RepositorioFechamentos(ABC):

    @abstractmethod
    def adicionar(self, fechamento: Fechamento) -> Fechamento:
        ...

    @abstractmethod
    def obter(self, fechamento_id: int) -> Fechamento:
        ...

    @abstractmethod
    def listar(self) -> list[Fechamento]:
        ...

    @abstractmethod
    def atualizar(self, fechamento: Fechamento) -> None:
        ...

    @abstractmethod
    def obter_por_periodo(self, conta_id: int, periodo: str) -> Fechamento | None:
        ...
