from typing import Any

from financeiro.aplicacao.portas import RegistroAuditoria


class RegistroAuditoriaEmMemoria(RegistroAuditoria):

    def __init__(self) -> None:
        self._registros: list[tuple[str, dict[str, Any]]] = []

    def registrar(self, nome: str, dados: dict[str, Any]) -> None:
        self._registros.append((nome, dict(dados)))

    def listar(self) -> list[tuple[str, dict[str, Any]]]:
        return [(nome, dict(dados)) for nome, dados in self._registros]
