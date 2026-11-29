from abc import ABC, abstractmethod
from enum import Enum


class EstrategiaRendimento(ABC):

    @abstractmethod
    def calcular(self, capital: float, meses: int) -> float:
        ...


class JurosSimples(EstrategiaRendimento):

    def __init__(self, taxa_mensal: float) -> None:
        if taxa_mensal < 0:
            raise ValueError("Taxa mensal nao pode ser negativa")
        self._taxa_mensal = taxa_mensal

    def calcular(self, capital: float, meses: int) -> float:
        if meses < 0:
            raise ValueError("Quantidade de meses nao pode ser negativa")
        return capital * (1 + self._taxa_mensal * meses)


class JurosCompostos(EstrategiaRendimento):

    def __init__(self, taxa_mensal: float) -> None:
        if taxa_mensal < 0:
            raise ValueError("Taxa mensal nao pode ser negativa")
        self._taxa_mensal = taxa_mensal

    def calcular(self, capital: float, meses: int) -> float:
        if meses < 0:
            raise ValueError("Quantidade de meses nao pode ser negativa")
        return capital * (1 + self._taxa_mensal) ** meses


class ModalidadeRendimento(Enum):
    POUPANCA = "poupanca"
    CDB = "cdb"


class CriadorEstrategiaRendimento:

    def criar(self, modalidade: ModalidadeRendimento, taxa_mensal: float) -> EstrategiaRendimento:
        if modalidade == ModalidadeRendimento.POUPANCA:
            return JurosSimples(taxa_mensal)
        if modalidade == ModalidadeRendimento.CDB:
            return JurosCompostos(taxa_mensal)
        raise ValueError(f"Modalidade de rendimento desconhecida: {modalidade}")
