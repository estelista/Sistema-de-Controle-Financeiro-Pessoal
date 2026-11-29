from collections import defaultdict
from collections.abc import Callable

from financeiro.aplicacao.portas import BarramentoEventos, Manipulador
from financeiro.dominio.eventos import EventoDeDominio

AoFalhar = Callable[[EventoDeDominio, Manipulador, Exception], None]


class BarramentoEmMemoria(BarramentoEventos):

    def __init__(self, ao_falhar: AoFalhar | None = None) -> None:
        self._manipuladores: dict[type[EventoDeDominio], list[Manipulador]] = defaultdict(list)
        self._ao_falhar = ao_falhar

    def inscrever(self, tipo_evento: type[EventoDeDominio], manipulador: Manipulador) -> None:
        self._manipuladores[tipo_evento].append(manipulador)

    def publicar(self, evento: EventoDeDominio) -> None:
        for manipulador in list(self._manipuladores[type(evento)]):
            if self._ao_falhar is None:
                manipulador(evento)
                continue
            try:
                manipulador(evento)
            except Exception as erro:
                self._ao_falhar(evento, manipulador, erro)
