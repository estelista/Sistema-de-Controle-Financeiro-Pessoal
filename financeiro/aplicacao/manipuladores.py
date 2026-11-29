from dataclasses import asdict

from financeiro.aplicacao.portas import Manipulador, Notificador, RegistroAuditoria
from financeiro.dominio.eventos import EventoDeDominio, ExtratoImportado, LancamentoRegistrado


class RegistrarNaAuditoria:

    def __init__(self, registro: RegistroAuditoria) -> None:
        self._registro = registro

    def __call__(self, evento: EventoDeDominio) -> None:
        self._registro.registrar(type(evento).__name__, asdict(evento))


class AlertarSaldoNegativo:

    def __init__(self, notificador: Notificador) -> None:
        self._notificador = notificador

    def __call__(self, evento: LancamentoRegistrado) -> None:
        if evento.saldo_apos < 0:
            self._notificador.notificar(
                f"Atencao: a conta {evento.conta_id} ficou negativa (saldo R$ {evento.saldo_apos:.2f})"
            )


class AlertarGastoAlto:

    def __init__(self, notificador: Notificador, limite: float) -> None:
        if limite <= 0:
            raise ValueError("Limite de gasto alto deve ser positivo")
        self._notificador = notificador
        self._limite = limite

    def __call__(self, evento: LancamentoRegistrado) -> None:
        if evento.tipo == "debito" and evento.valor >= self._limite:
            self._notificador.notificar(
                f"Gasto alto em {evento.categoria}: R$ {evento.valor:.2f} (limite R$ {self._limite:.2f})"
            )


class AvisarImportacaoConcluida:

    def __init__(self, notificador: Notificador) -> None:
        self._notificador = notificador

    def __call__(self, evento: ExtratoImportado) -> None:
        self._notificador.notificar(
            f"Importacao concluida: {evento.quantidade} lancamento(s) do banco {evento.banco} na conta {evento.conta_id}"
        )


class RegistrarFalhaDeManipulador:

    def __init__(self, registro: RegistroAuditoria) -> None:
        self._registro = registro

    def __call__(self, evento: EventoDeDominio, manipulador: Manipulador, erro: Exception) -> None:
        self._registro.registrar(
            "FalhaDeManipulador",
            {
                "evento": type(evento).__name__,
                "manipulador": type(manipulador).__name__,
                "erro": f"{type(erro).__name__}: {erro}",
            },
        )
