import sqlite3

from financeiro.aplicacao.portas import UnidadeDeTrabalho


class UnidadeDeTrabalhoSQLite(UnidadeDeTrabalho):

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def _iniciar(self) -> None:
        if self._conexao.in_transaction:
            raise RuntimeError("Ja existe uma transacao aberta nesta conexao")

    def _confirmar(self) -> None:
        self._conexao.commit()

    def _desfazer(self) -> None:
        self._conexao.rollback()


class UnidadeDeTrabalhoEmMemoria(UnidadeDeTrabalho):

    def __init__(self, *armazens) -> None:
        self._armazens = armazens
        self._estados: list = []

    def _iniciar(self) -> None:
        self._estados = [armazem.capturar_estado() for armazem in self._armazens]

    def _confirmar(self) -> None:
        self._estados = []

    def _desfazer(self) -> None:
        for armazem, estado in zip(self._armazens, self._estados):
            armazem.restaurar_estado(estado)
        self._estados = []
