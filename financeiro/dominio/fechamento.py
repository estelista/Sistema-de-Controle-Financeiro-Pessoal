from enum import Enum

from financeiro.dominio.erros import IdentidadeJaAtribuidaError, PeriodoFechadoError, TransicaoInvalidaError
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.periodo import validar_periodo


class StatusFechamento(Enum): 
    ABERTO = "aberto"
    FECHADO = "fechado"


class Fechamento:

    def __init__(
        self,
        periodo: str,
        lancamentos: list[Lancamento],
        conta_id: int | None = None,
        status: StatusFechamento = StatusFechamento.ABERTO,
    ) -> None:
        self._id: int | None = None
        self._periodo = validar_periodo(periodo)
        self._conta_id = conta_id
        self._status = status
        self._lancamentos: list[Lancamento] = []
        for lancamento in lancamentos:
            self._validar_lancamento(lancamento)
            self._lancamentos.append(lancamento)

    @classmethod
    def reconstituir(
        cls,
        id: int,
        periodo: str,
        lancamentos: list[Lancamento],
        conta_id: int | None,
        status: StatusFechamento,
    ) -> "Fechamento":
        fechamento = cls(periodo, lancamentos, conta_id, status)
        fechamento.atribuir_id(id)
        return fechamento

    def _validar_lancamento(self, lancamento: Lancamento) -> None:
        if lancamento.periodo != self._periodo:
            raise ValueError(
                f"Lancamento de {lancamento.periodo} nao pertence ao fechamento de {self._periodo}"
            )
        if self._conta_id is not None and lancamento.conta_id != self._conta_id:
            raise ValueError("Lancamento de outra conta nao pertence a este fechamento")

    @property
    def id(self) -> int | None:
        return self._id

    def atribuir_id(self, id: int) -> None:
        if self._id is not None:
            raise IdentidadeJaAtribuidaError(f"Fechamento ja possui id {self._id}")
        self._id = id

    @property
    def periodo(self) -> str:
        return self._periodo

    @property
    def conta_id(self) -> int | None:
        return self._conta_id

    @property
    def status(self) -> StatusFechamento:
        return self._status

    @property
    def lancamentos(self) -> list[Lancamento]:
        return list(self._lancamentos)

    def esta_fechado(self) -> bool:
        return self._status == StatusFechamento.FECHADO

    def fechar(self) -> None:
        if self._status != StatusFechamento.ABERTO:
            raise TransicaoInvalidaError(f"O periodo {self._periodo} ja esta fechado")
        self._status = StatusFechamento.FECHADO

    def reabrir(self) -> None:
        if self._status != StatusFechamento.FECHADO:
            raise TransicaoInvalidaError(f"O periodo {self._periodo} nao esta fechado")
        self._status = StatusFechamento.ABERTO

    def garantir_aberto(self) -> None:
        if self.esta_fechado():
            raise PeriodoFechadoError(self._periodo)

    def quantidade_lancamentos(self) -> int:
        return len(self._lancamentos)

    def total_debitos(self) -> float:
        return sum(l.valor for l in self._lancamentos if l.eh_debito())

    def total_creditos(self) -> float:
        return sum(l.valor for l in self._lancamentos if l.eh_credito())

    def saldo(self) -> float:
        return self.total_creditos() - self.total_debitos()
