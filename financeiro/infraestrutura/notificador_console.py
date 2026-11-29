from collections.abc import Callable

from financeiro.aplicacao.portas import Notificador


class NotificadorConsole(Notificador):

    def __init__(self, saida: Callable[[str], None] = print) -> None:
        self._saida = saida

    def notificar(self, mensagem: str) -> None:
        self._saida(f"[aviso] {mensagem}")
