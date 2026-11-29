from collections.abc import Callable
from datetime import date

from financeiro.aplicacao.portas import BancoOrigem
from financeiro.composicao import Sistema
from financeiro.dominio.erros import ErroDeDominio
from financeiro.entrada.formatacao import formatar_conta, formatar_extrato, formatar_lancamento, formatar_periodo

NOME_CONTA = "Carteira"
PERIODO = "2026-08"

EXTRATO_BANCO_ALFA = [
    "2026-08-03;Mercado Bom Preco;-152.40",
    "2026-08-05;Salario ACME;3500.00",
    "2026-08-09;Uber centro;-23.90",
    "2026-08-12;Farmacia Sao Joao;-41.75",
    "2026-08-15;Pix recebido Ana;80.00",
    "2026-08-20;Livraria;-89.90",
]


def executar_cenario(sistema: Sistema, saida: Callable[[str], None] = print) -> None:
    existente = next((c for c in sistema.listar_contas.executar() if c.nome == NOME_CONTA), None)
    if existente is None:
        _primeira_execucao(sistema, saida)
    else:
        _execucao_seguinte(sistema, existente.id, saida)


def _primeira_execucao(sistema: Sistema, saida: Callable[[str], None]) -> None:
    saida(f"== Cenario: primeira execucao (armazenamento: {sistema.armazenamento}) ==")
    conta = sistema.abrir_conta.executar(NOME_CONTA, 1000.0)
    saida(f"Conta aberta: {formatar_conta(conta)}")

    saida("\n-- Lancamento manual sem categoria (a cadeia de regras decide) --")
    aluguel = sistema.registrar_lancamento.executar(conta.id, "Aluguel agosto", 1200.0, date(2026, 8, 1), "debito")
    saida(formatar_lancamento(aluguel))

    saida("\n-- Importacao do extrato do Banco Alfa --")
    for lancamento in sistema.importar_extrato.executar(conta.id, BancoOrigem.ALFA, EXTRATO_BANCO_ALFA):
        saida(formatar_lancamento(lancamento))

    saida(f"\n-- Fechamento de {PERIODO} --")
    fechamento = sistema.fechar_periodo.executar(conta.id, PERIODO)
    saida(formatar_periodo(fechamento))
    saida(formatar_extrato(sistema.gerar_extrato.executar(conta.id, PERIODO)))
    saida(formatar_conta(sistema.consultar_conta.executar(conta.id)))

    saida("\n-- Auditoria desta execucao --")
    for nome, dados in sistema.consultar_auditoria.executar():
        saida(f"{nome}: {dados}")


def _execucao_seguinte(sistema: Sistema, conta_id: int, saida: Callable[[str], None]) -> None:
    saida(f"== Cenario: dados encontrados (armazenamento: {sistema.armazenamento}) ==")
    saida(f"Conta recuperada: {formatar_conta(sistema.consultar_conta.executar(conta_id))}")
    periodo = sistema.consultar_periodo.executar(conta_id, PERIODO)
    saida(formatar_periodo(periodo))
    saida(f"Lancamentos guardados: {len(sistema.listar_lancamentos.executar(conta_id))}")

    if not periodo.esta_fechado():
        saida(f"\n-- {PERIODO} ainda esta aberto (a execucao anterior parou antes de fechar); fechando agora --")
        saida(formatar_periodo(sistema.fechar_periodo.executar(conta_id, PERIODO)))
        return

    saida(f"\n-- Tentando lancar em {PERIODO}, que ja foi fechado --")
    try:
        sistema.registrar_lancamento.executar(conta_id, "Padaria", 15.0, date(2026, 8, 30), "debito")
    except ErroDeDominio as erro:
        saida(f"Recusado: {erro}")
