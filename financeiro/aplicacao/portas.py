from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from enum import Enum
from types import TracebackType
from typing import Any

from financeiro.dominio.eventos import EventoDeDominio
from financeiro.dominio.extrato import Extrato


class UnidadeDeTrabalho(ABC):

    def __enter__(self) -> "UnidadeDeTrabalho":
        self._confirmada = False
        self._iniciar()
        return self

    def __exit__(
        self,
        tipo_erro: type[BaseException] | None,
        erro: BaseException | None,
        rastro: TracebackType | None,
    ) -> None:
        if not self._confirmada:
            self._desfazer()

    def confirmar(self) -> None:
        self._confirmar()
        self._confirmada = True

    @abstractmethod
    def _iniciar(self) -> None:
        ...

    @abstractmethod
    def _confirmar(self) -> None:
        ...

    @abstractmethod
    def _desfazer(self) -> None:
        ...


Manipulador = Callable[[EventoDeDominio], None]


class BarramentoEventos(ABC):

    @abstractmethod
    def inscrever(self, tipo_evento: type[EventoDeDominio], manipulador: Manipulador) -> None:
        ...

    @abstractmethod
    def publicar(self, evento: EventoDeDominio) -> None:
        ...


class RegistroAuditoria(ABC):

    @abstractmethod
    def registrar(self, nome: str, dados: dict[str, Any]) -> None:
        ...

    @abstractmethod
    def listar(self) -> list[tuple[str, dict[str, Any]]]:
        ...


class Notificador(ABC):

    @abstractmethod
    def notificar(self, mensagem: str) -> None:
        ...


class BancoOrigem(Enum):
    ALFA = "alfa"
    BETA = "beta"


@dataclass(frozen=True)
class LinhaExtrato:
    descricao: str
    valor: float
    data: date
    tipo: str


class Importador(ABC):

    @abstractmethod
    def importar(self, linhas: list[str]) -> list[LinhaExtrato]:
        ...


class FabricaImportador(ABC):

    @abstractmethod
    def criar(self, banco: BancoOrigem) -> Importador:
        ...


class FormatoRelatorio(Enum):
    CSV = "csv"
    HTML = "html"
    PDF = "pdf"


class ExportadorRelatorio(ABC):

    @abstractmethod
    def exportar(self, extrato: Extrato, caminho_saida: str) -> str:
        ...


class FabricaExportador(ABC):

    @abstractmethod
    def criar(self, formato: FormatoRelatorio) -> ExportadorRelatorio:
        ...
