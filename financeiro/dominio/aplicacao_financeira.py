from datetime import date

from financeiro.dominio.estrategia_rendimento import EstrategiaRendimento


class AplicacaoFinanceira:

    def __init__(
        self,
        descricao: str,
        valor_aplicado: float,
        data_aplicacao: date,
        estrategia_rendimento: EstrategiaRendimento,
    ) -> None:
        if valor_aplicado <= 0:
            raise ValueError("Valor aplicado deve ser positivo")
        self._descricao = descricao
        self._valor_aplicado = valor_aplicado
        self._data_aplicacao = data_aplicacao
        self._estrategia_rendimento = estrategia_rendimento

    @property
    def descricao(self) -> str:
        return self._descricao

    @property
    def valor_aplicado(self) -> float:
        return self._valor_aplicado

    @property
    def data_aplicacao(self) -> date:
        return self._data_aplicacao

    def calcular_valor_atual(self, meses: int) -> float:
        return self._estrategia_rendimento.calcular(self._valor_aplicado, meses)

    def calcular_rendimento(self, meses: int) -> float:
        return self.calcular_valor_atual(meses) - self._valor_aplicado
