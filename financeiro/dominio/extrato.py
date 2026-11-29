from financeiro.dominio.conciliacao import Conciliacao
from financeiro.dominio.estrategia_correcao import EstrategiaCorrecaoMonetaria
from financeiro.dominio.fechamento import Fechamento


class Extrato:

    def __init__(self, periodo: str, fechamentos: list[Fechamento]) -> None:
        self._periodo = periodo
        self._fechamentos = list(fechamentos)

    @property
    def periodo(self) -> str:
        return self._periodo

    def total_lancamentos(self) -> int:
        return sum(f.quantidade_lancamentos() for f in self._fechamentos)

    def total_debitos(self) -> float:
        return sum(f.total_debitos() for f in self._fechamentos)

    def total_creditos(self) -> float:
        return sum(f.total_creditos() for f in self._fechamentos)

    def saldo_final(self) -> float:
        return self.total_creditos() - self.total_debitos()

    def saldo_final_corrigido(self, estrategia_correcao: EstrategiaCorrecaoMonetaria | None = None) -> float:
        saldo = self.saldo_final()
        if estrategia_correcao is None:
            return saldo
        return estrategia_correcao.calcular(saldo)

    def possui_conciliacao_pendente(self, conciliacoes: list[Conciliacao]) -> bool:
        return any(not c.esta_conciliada() for c in conciliacoes)

    def gerar_resumo(self) -> str:
        return (
            f"Extrato - {self._periodo}\n"
            f"Lancamentos: {self.total_lancamentos()}\n"
            f"Debitos: R$ {self.total_debitos():.2f}\n"
            f"Creditos: R$ {self.total_creditos():.2f}\n"
            f"Saldo final: R$ {self.saldo_final():.2f}"
        )
