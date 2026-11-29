from financeiro.dominio.conta import Conta
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento


def formatar_dinheiro(valor: float) -> str:
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {texto}" if valor < 0 else f"R$ {texto}"


def formatar_conta(conta: Conta) -> str:
    return f"#{conta.id} {conta.nome}: saldo {formatar_dinheiro(conta.saldo)}"


def formatar_lancamento(lancamento: Lancamento) -> str:
    sinal = "-" if lancamento.eh_debito() else "+"
    return (
        f"#{lancamento.id} {lancamento.data.strftime('%d/%m/%Y')} {lancamento.descricao:<24} "
        f"{sinal}{formatar_dinheiro(lancamento.valor):>14}  [{lancamento.categoria.nome}]"
    )


def formatar_periodo(fechamento: Fechamento) -> str:
    return f"Periodo {fechamento.periodo}: {fechamento.status.value} ({fechamento.quantidade_lancamentos()} lancamentos)"


def formatar_extrato(extrato: Extrato) -> str:
    return "\n".join(
        [
            f"Extrato {extrato.periodo}",
            f"  Lancamentos: {extrato.total_lancamentos()}",
            f"  Debitos:     {formatar_dinheiro(extrato.total_debitos())}",
            f"  Creditos:    {formatar_dinheiro(extrato.total_creditos())}",
            f"  Resultado:   {formatar_dinheiro(extrato.saldo_final())}",
        ]
    )
