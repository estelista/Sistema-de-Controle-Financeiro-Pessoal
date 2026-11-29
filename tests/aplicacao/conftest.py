from dataclasses import dataclass

import pytest

from financeiro.aplicacao.portas import BarramentoEventos, Manipulador, Notificador
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.categorizacao import RegraPadrao, RegraPorPalavraChave, RegraPorTipo, montar_cadeia
from financeiro.dominio.eventos import EventoDeDominio
from financeiro.infraestrutura.repositorios_memoria import (
    RepositorioContasEmMemoria,
    RepositorioFechamentosEmMemoria,
    RepositorioLancamentosEmMemoria,
)
from financeiro.infraestrutura.unidade_de_trabalho import UnidadeDeTrabalhoEmMemoria


class BarramentoQueGrava(BarramentoEventos):

    def __init__(self) -> None:
        self.publicados: list[EventoDeDominio] = []

    def inscrever(self, tipo_evento: type[EventoDeDominio], manipulador: Manipulador) -> None:
        raise AssertionError("o caso de uso nao deveria inscrever manipuladores")

    def publicar(self, evento: EventoDeDominio) -> None:
        self.publicados.append(evento)

    def tipos(self) -> list[str]:
        return [type(evento).__name__ for evento in self.publicados]


class NotificadorQueGrava(Notificador):

    def __init__(self) -> None:
        self.mensagens: list[str] = []

    def notificar(self, mensagem: str) -> None:
        self.mensagens.append(mensagem)


@dataclass
class Ambiente:
    contas: RepositorioContasEmMemoria
    lancamentos: RepositorioLancamentosEmMemoria
    fechamentos: RepositorioFechamentosEmMemoria
    unidade_de_trabalho: UnidadeDeTrabalhoEmMemoria
    barramento: BarramentoQueGrava
    categorizador: object


@pytest.fixture
def ambiente() -> Ambiente:
    contas = RepositorioContasEmMemoria()
    lancamentos = RepositorioLancamentosEmMemoria()
    fechamentos = RepositorioFechamentosEmMemoria(lancamentos)
    categorizador = montar_cadeia(
        [
            RegraPorPalavraChave(Categoria("Alimentacao"), ["mercado"]),
            RegraPorTipo("credito", Categoria("Receitas")),
            RegraPadrao(Categoria("Importado")),
        ]
    )
    return Ambiente(
        contas,
        lancamentos,
        fechamentos,
        UnidadeDeTrabalhoEmMemoria(contas, lancamentos, fechamentos),
        BarramentoQueGrava(),
        categorizador,
    )


@pytest.fixture
def notificador() -> NotificadorQueGrava:
    return NotificadorQueGrava()
