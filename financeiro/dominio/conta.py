from financeiro.dominio.erros import IdentidadeJaAtribuidaError
from financeiro.dominio.lancamento import Lancamento


class Conta:

    def __init__(self, nome: str, saldo: float = 0.0) -> None:
        nome = nome.strip()
        if not nome:
            raise ValueError("Nome da conta nao pode ser vazio")
        self._id: int | None = None
        self._nome = nome
        self._saldo = saldo

    @classmethod
    def reconstituir(cls, id: int, nome: str, saldo: float) -> "Conta":
        conta = cls(nome, saldo)
        conta.atribuir_id(id)
        return conta

    @property
    def id(self) -> int | None:
        return self._id

    def atribuir_id(self, id: int) -> None:
        if self._id is not None:
            raise IdentidadeJaAtribuidaError(f"Conta ja possui id {self._id}")
        self._id = id

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def saldo(self) -> float:
        return self._saldo

    def esta_negativa(self) -> bool:
        return self._saldo < 0

    def creditar(self, valor: float) -> None:
        if valor <= 0:
            raise ValueError("Valor de credito deve ser positivo")
        self._saldo += valor

    def debitar(self, valor: float) -> None:
        if valor <= 0:
            raise ValueError("Valor de debito deve ser positivo")
        self._saldo -= valor

    def aplicar(self, lancamento: Lancamento) -> None:
        if lancamento.conta_id != self._id:
            raise ValueError(
                f"Lancamento da conta {lancamento.conta_id} nao pode ser aplicado na conta {self._id}"
            )
        if lancamento.eh_debito():
            self.debitar(lancamento.valor)
        else:
            self.creditar(lancamento.valor)
