import sqlite3
from datetime import date

from financeiro.dominio.categoria import Categoria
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


class RepositorioContasSQLite(RepositorioContas):

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def adicionar(self, conta: Conta) -> Conta:
        if conta.id is not None:
            raise ValueError("Conta ja persistida; use atualizar")
        try:
            cursor = self._conexao.execute(
                "INSERT INTO contas (nome, saldo) VALUES (?, ?)", (conta.nome, conta.saldo)
            )
        except sqlite3.IntegrityError as erro:
            raise ContaJaExisteError(conta.nome) from erro
        conta.atribuir_id(cursor.lastrowid)
        return conta

    def obter(self, conta_id: int) -> Conta:
        linha = self._conexao.execute(
            "SELECT id, nome, saldo FROM contas WHERE id = ?", (conta_id,)
        ).fetchone()
        if linha is None:
            raise ContaNaoEncontradaError(conta_id)
        return self._reconstituir(linha)

    def listar(self) -> list[Conta]:
        linhas = self._conexao.execute("SELECT id, nome, saldo FROM contas ORDER BY id").fetchall()
        return [self._reconstituir(linha) for linha in linhas]

    def atualizar(self, conta: Conta) -> None:
        cursor = self._conexao.execute(
            "UPDATE contas SET nome = ?, saldo = ? WHERE id = ?", (conta.nome, conta.saldo, conta.id)
        )
        if cursor.rowcount == 0:
            raise ContaNaoEncontradaError(conta.id)

    def buscar_por_nome(self, nome: str) -> Conta | None:
        linha = self._conexao.execute(
            "SELECT id, nome, saldo FROM contas WHERE nome = ?", (nome,)
        ).fetchone()
        return None if linha is None else self._reconstituir(linha)

    def _reconstituir(self, linha: tuple) -> Conta:
        id, nome, saldo = linha
        return Conta.reconstituir(id, nome, saldo)


class RepositorioLancamentosSQLite(RepositorioLancamentos):

    COLUNAS = "id, descricao, valor, data, categoria, tipo, conta_id"

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def adicionar(self, lancamento: Lancamento) -> Lancamento:
        if lancamento.id is not None:
            raise ValueError("Lancamento ja persistido; use atualizar")
        if lancamento.conta_id is None:
            raise ValueError("Lancamento precisa pertencer a uma conta para ser salvo")
        cursor = self._conexao.execute(
            "INSERT INTO lancamentos (conta_id, descricao, valor, data, categoria, tipo) VALUES (?, ?, ?, ?, ?, ?)",
            (
                lancamento.conta_id,
                lancamento.descricao,
                lancamento.valor,
                lancamento.data.isoformat(),
                lancamento.categoria.nome,
                lancamento.tipo,
            ),
        )
        lancamento.atribuir_id(cursor.lastrowid)
        return lancamento

    def obter(self, lancamento_id: int) -> Lancamento:
        linha = self._conexao.execute(
            f"SELECT {self.COLUNAS} FROM lancamentos WHERE id = ?", (lancamento_id,)
        ).fetchone()
        if linha is None:
            raise LancamentoNaoEncontradoError(lancamento_id)
        return self._reconstituir(linha)

    def listar(self) -> list[Lancamento]:
        return self._consultar("", ())

    def atualizar(self, lancamento: Lancamento) -> None:
        cursor = self._conexao.execute(
            "UPDATE lancamentos SET descricao = ?, valor = ?, data = ?, categoria = ?, tipo = ?, conta_id = ? WHERE id = ?",
            (
                lancamento.descricao,
                lancamento.valor,
                lancamento.data.isoformat(),
                lancamento.categoria.nome,
                lancamento.tipo,
                lancamento.conta_id,
                lancamento.id,
            ),
        )
        if cursor.rowcount == 0:
            raise LancamentoNaoEncontradoError(lancamento.id)

    def listar_por_conta(self, conta_id: int) -> list[Lancamento]:
        return self._consultar("WHERE conta_id = ?", (conta_id,))

    def listar_por_periodo(self, conta_id: int, periodo: str) -> list[Lancamento]:
        return self._consultar("WHERE conta_id = ? AND substr(data, 1, 7) = ?", (conta_id, periodo))

    def _consultar(self, filtro: str, parametros: tuple) -> list[Lancamento]:
        linhas = self._conexao.execute(
            f"SELECT {self.COLUNAS} FROM lancamentos {filtro} ORDER BY data, id", parametros
        ).fetchall()
        return [self._reconstituir(linha) for linha in linhas]

    def _reconstituir(self, linha: tuple) -> Lancamento:
        id, descricao, valor, data, categoria, tipo, conta_id = linha
        return Lancamento.reconstituir(
            id, descricao, valor, date.fromisoformat(data), Categoria(categoria), tipo, conta_id
        )


class RepositorioFechamentosSQLite(RepositorioFechamentos):

    def __init__(self, conexao: sqlite3.Connection, lancamentos: RepositorioLancamentos) -> None:
        self._conexao = conexao
        self._lancamentos = lancamentos

    def adicionar(self, fechamento: Fechamento) -> Fechamento:
        if fechamento.id is not None:
            raise ValueError("Fechamento ja persistido; use atualizar")
        if fechamento.conta_id is None:
            raise ValueError("Fechamento precisa pertencer a uma conta para ser salvo")
        try:
            cursor = self._conexao.execute(
                "INSERT INTO fechamentos (conta_id, periodo, status) VALUES (?, ?, ?)",
                (fechamento.conta_id, fechamento.periodo, fechamento.status.value),
            )
        except sqlite3.IntegrityError as erro:
            raise ValueError(f"Ja existe fechamento de {fechamento.periodo} para esta conta") from erro
        fechamento.atribuir_id(cursor.lastrowid)
        return fechamento

    def obter(self, fechamento_id: int) -> Fechamento:
        linha = self._conexao.execute(
            "SELECT id, conta_id, periodo, status FROM fechamentos WHERE id = ?", (fechamento_id,)
        ).fetchone()
        if linha is None:
            raise FechamentoNaoEncontradoError(str(fechamento_id))
        return self._reconstituir(linha)

    def listar(self) -> list[Fechamento]:
        linhas = self._conexao.execute(
            "SELECT id, conta_id, periodo, status FROM fechamentos ORDER BY id"
        ).fetchall()
        return [self._reconstituir(linha) for linha in linhas]

    def atualizar(self, fechamento: Fechamento) -> None:
        cursor = self._conexao.execute(
            "UPDATE fechamentos SET status = ? WHERE id = ?", (fechamento.status.value, fechamento.id)
        )
        if cursor.rowcount == 0:
            raise FechamentoNaoEncontradoError(str(fechamento.id))

    def obter_por_periodo(self, conta_id: int, periodo: str) -> Fechamento | None:
        linha = self._conexao.execute(
            "SELECT id, conta_id, periodo, status FROM fechamentos WHERE conta_id = ? AND periodo = ?",
            (conta_id, periodo),
        ).fetchone()
        return None if linha is None else self._reconstituir(linha)

    def _reconstituir(self, linha: tuple) -> Fechamento:
        id, conta_id, periodo, status = linha
        lancamentos = self._lancamentos.listar_por_periodo(conta_id, periodo)
        return Fechamento.reconstituir(id, periodo, lancamentos, conta_id, StatusFechamento(status))
