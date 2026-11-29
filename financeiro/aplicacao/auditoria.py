from typing import Any

from financeiro.aplicacao.portas import RegistroAuditoria


class ConsultarAuditoria:

    def __init__(self, registro: RegistroAuditoria) -> None:
        self._registro = registro

    def executar(self) -> list[tuple[str, dict[str, Any]]]:
        return self._registro.listar()
