from dataclasses import dataclass
from datetime import date

from financeiro.dominio.aplicacao_financeira import AplicacaoFinanceira
from financeiro.dominio.estrategia_rendimento import CriadorEstrategiaRendimento, ModalidadeRendimento


@dataclass(frozen=True)
class ResultadoSimulacao:
    descricao: str
    valor_aplicado: float
    meses: int
    valor_final: float
    rendimento: float


class SimularAplicacao:

    def __init__(self, criador_estrategia: CriadorEstrategiaRendimento) -> None:
        self._criador_estrategia = criador_estrategia

    def executar(
        self,
        descricao: str,
        valor: float,
        meses: int,
        modalidade: ModalidadeRendimento,
        taxa_mensal: float,
    ) -> ResultadoSimulacao:
        estrategia = self._criador_estrategia.criar(modalidade, taxa_mensal)
        aplicacao = AplicacaoFinanceira(descricao, valor, date.today(), estrategia)
        return ResultadoSimulacao(
            descricao=descricao,
            valor_aplicado=valor,
            meses=meses,
            valor_final=aplicacao.calcular_valor_atual(meses),
            rendimento=aplicacao.calcular_rendimento(meses),
        )
