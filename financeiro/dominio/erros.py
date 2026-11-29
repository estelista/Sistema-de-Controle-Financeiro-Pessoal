class ErroDeDominio(Exception):
    pass


class ContaNaoEncontradaError(ErroDeDominio):

    def __init__(self, conta_id: int) -> None:
        super().__init__(f"Conta {conta_id} nao encontrada")
        self.conta_id = conta_id


class ContaJaExisteError(ErroDeDominio):

    def __init__(self, nome: str) -> None:
        super().__init__(f"Ja existe uma conta chamada '{nome}'")
        self.nome = nome


class LancamentoNaoEncontradoError(ErroDeDominio):

    def __init__(self, lancamento_id: int) -> None:
        super().__init__(f"Lancamento {lancamento_id} nao encontrado")
        self.lancamento_id = lancamento_id


class FechamentoNaoEncontradoError(ErroDeDominio):

    def __init__(self, referencia: str) -> None:
        super().__init__(f"Fechamento {referencia} nao encontrado")
        self.referencia = referencia


class PeriodoFechadoError(ErroDeDominio):

    def __init__(self, periodo: str) -> None:
        super().__init__(f"O periodo {periodo} esta fechado e nao aceita lancamentos")
        self.periodo = periodo


class TransicaoInvalidaError(ErroDeDominio):
    pass


class IdentidadeJaAtribuidaError(ErroDeDominio):
    pass
