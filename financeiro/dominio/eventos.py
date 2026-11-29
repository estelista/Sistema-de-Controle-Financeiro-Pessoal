from dataclasses import dataclass


@dataclass(frozen=True)
class EventoDeDominio:
    pass


@dataclass(frozen=True)
class ContaAberta(EventoDeDominio):
    conta_id: int
    nome: str
    saldo_inicial: float


@dataclass(frozen=True)
class LancamentoRegistrado(EventoDeDominio):
    lancamento_id: int
    conta_id: int
    tipo: str
    valor: float
    categoria: str
    saldo_apos: float


@dataclass(frozen=True)
class ExtratoImportado(EventoDeDominio):
    conta_id: int
    banco: str
    quantidade: int


@dataclass(frozen=True)
class PeriodoFechado(EventoDeDominio):
    fechamento_id: int
    conta_id: int
    periodo: str
    saldo_do_periodo: float


@dataclass(frozen=True)
class PeriodoReaberto(EventoDeDominio):
    fechamento_id: int
    conta_id: int
    periodo: str


@dataclass(frozen=True)
class LancamentoRecategorizado(EventoDeDominio):
    lancamento_id: int
    conta_id: int
    categoria_anterior: str
    categoria_nova: str
