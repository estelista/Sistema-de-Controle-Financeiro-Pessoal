import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from financeiro.aplicacao.auditoria import ConsultarAuditoria
from financeiro.aplicacao.contas import AbrirConta, ConsultarConta, ListarContas
from financeiro.aplicacao.fechamentos import ConsultarPeriodo, FecharPeriodo, ReabrirPeriodo
from financeiro.aplicacao.importacao import ImportarExtrato
from financeiro.aplicacao.lancamentos import ListarLancamentos, RecategorizarLancamento, RegistrarLancamento
from financeiro.aplicacao.manipuladores import (
    AlertarGastoAlto,
    AlertarSaldoNegativo,
    AvisarImportacaoConcluida,
    RegistrarFalhaDeManipulador,
    RegistrarNaAuditoria,
)
from financeiro.aplicacao.relatorios import ExportarExtrato, GerarExtrato
from financeiro.aplicacao.simulacao import SimularAplicacao
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.categorizacao import (
    RegraCategorizacao,
    RegraPadrao,
    RegraPorPalavraChave,
    RegraPorTipo,
    montar_cadeia,
)
from financeiro.dominio.estrategia_rendimento import CriadorEstrategiaRendimento
from financeiro.dominio.eventos import (
    ContaAberta,
    ExtratoImportado,
    LancamentoRecategorizado,
    LancamentoRegistrado,
    PeriodoFechado,
    PeriodoReaberto,
)
from financeiro.infraestrutura.auditoria_em_memoria import RegistroAuditoriaEmMemoria
from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria
from financeiro.infraestrutura.conexao_sqlite import abrir_conexao
from financeiro.infraestrutura.exportadores import CriadorExportador
from financeiro.infraestrutura.importadores import CriadorImportador
from financeiro.infraestrutura.notificador_console import NotificadorConsole
from financeiro.infraestrutura.repositorios_memoria import (
    RepositorioContasEmMemoria,
    RepositorioFechamentosEmMemoria,
    RepositorioLancamentosEmMemoria,
)
from financeiro.infraestrutura.repositorios_sqlite import (
    RepositorioContasSQLite,
    RepositorioFechamentosSQLite,
    RepositorioLancamentosSQLite,
)
from financeiro.infraestrutura.unidade_de_trabalho import UnidadeDeTrabalhoEmMemoria, UnidadeDeTrabalhoSQLite

LIMITE_GASTO_ALTO = 1000.0

TODOS_OS_EVENTOS = (
    ContaAberta,
    LancamentoRegistrado,
    LancamentoRecategorizado,
    ExtratoImportado,
    PeriodoFechado,
    PeriodoReaberto,
)


@dataclass
class Sistema:
    abrir_conta: AbrirConta
    consultar_conta: ConsultarConta
    listar_contas: ListarContas
    registrar_lancamento: RegistrarLancamento
    recategorizar_lancamento: RecategorizarLancamento
    listar_lancamentos: ListarLancamentos
    importar_extrato: ImportarExtrato
    fechar_periodo: FecharPeriodo
    reabrir_periodo: ReabrirPeriodo
    consultar_periodo: ConsultarPeriodo
    gerar_extrato: GerarExtrato
    exportar_extrato: ExportarExtrato
    simular_aplicacao: SimularAplicacao
    consultar_auditoria: ConsultarAuditoria
    armazenamento: str
    encerrar: Callable[[], None]


def montar_categorizador() -> RegraCategorizacao:
    return montar_cadeia(
        [
            RegraPorPalavraChave(Categoria("Salario"), ["salario", "pagamento empresa"]),
            RegraPorPalavraChave(Categoria("Alimentacao"), ["mercado", "padaria", "restaurante", "ifood", "acougue"]),
            RegraPorPalavraChave(Categoria("Transporte"), ["uber", "onibus", "combustivel", "posto"]),
            RegraPorPalavraChave(Categoria("Moradia"), ["aluguel", "condominio", "energia", "agua", "internet"]),
            RegraPorPalavraChave(Categoria("Saude"), ["farmacia", "consulta", "drogaria"]),
            RegraPorTipo("credito", Categoria("Outras receitas")),
            RegraPadrao(Categoria("Importado")),
        ]
    )


def montar_sistema(
    armazenamento: str = "memoria",
    caminho_banco: str = "financeiro.db",
    saida: Callable[[str], None] = print,
) -> Sistema:
    conexao: sqlite3.Connection | None = None
    if armazenamento == "memoria":
        contas = RepositorioContasEmMemoria()
        lancamentos = RepositorioLancamentosEmMemoria()
        fechamentos = RepositorioFechamentosEmMemoria(lancamentos)
        unidade_de_trabalho = UnidadeDeTrabalhoEmMemoria(contas, lancamentos, fechamentos)
    elif armazenamento == "sqlite":
        conexao = abrir_conexao(caminho_banco)
        contas = RepositorioContasSQLite(conexao)
        lancamentos = RepositorioLancamentosSQLite(conexao)
        fechamentos = RepositorioFechamentosSQLite(conexao, lancamentos)
        unidade_de_trabalho = UnidadeDeTrabalhoSQLite(conexao)
    else:
        raise ValueError(f"Armazenamento desconhecido: {armazenamento!r} (use 'memoria' ou 'sqlite')")

    auditoria = RegistroAuditoriaEmMemoria()
    notificador = NotificadorConsole(saida)
    barramento = BarramentoEmMemoria(ao_falhar=RegistrarFalhaDeManipulador(auditoria))

    registrar_na_auditoria = RegistrarNaAuditoria(auditoria)
    for tipo_evento in TODOS_OS_EVENTOS:
        barramento.inscrever(tipo_evento, registrar_na_auditoria)
    barramento.inscrever(LancamentoRegistrado, AlertarSaldoNegativo(notificador))
    barramento.inscrever(LancamentoRegistrado, AlertarGastoAlto(notificador, LIMITE_GASTO_ALTO))
    barramento.inscrever(ExtratoImportado, AvisarImportacaoConcluida(notificador))

    categorizador = montar_categorizador()
    consultar_periodo = ConsultarPeriodo(contas, lancamentos, fechamentos)
    gerar_extrato = GerarExtrato(consultar_periodo)

    def encerrar() -> None:
        if conexao is not None:
            conexao.close()

    return Sistema(
        abrir_conta=AbrirConta(contas, unidade_de_trabalho, barramento),
        consultar_conta=ConsultarConta(contas),
        listar_contas=ListarContas(contas),
        registrar_lancamento=RegistrarLancamento(
            contas, lancamentos, fechamentos, unidade_de_trabalho, barramento, categorizador
        ),
        recategorizar_lancamento=RecategorizarLancamento(lancamentos, fechamentos, unidade_de_trabalho, barramento),
        listar_lancamentos=ListarLancamentos(contas, lancamentos),
        importar_extrato=ImportarExtrato(
            contas, lancamentos, fechamentos, unidade_de_trabalho, barramento, CriadorImportador(), categorizador
        ),
        fechar_periodo=FecharPeriodo(contas, lancamentos, fechamentos, unidade_de_trabalho, barramento),
        reabrir_periodo=ReabrirPeriodo(fechamentos, unidade_de_trabalho, barramento),
        consultar_periodo=consultar_periodo,
        gerar_extrato=gerar_extrato,
        exportar_extrato=ExportarExtrato(gerar_extrato, CriadorExportador()),
        simular_aplicacao=SimularAplicacao(CriadorEstrategiaRendimento()),
        consultar_auditoria=ConsultarAuditoria(auditoria),
        armazenamento=armazenamento,
        encerrar=encerrar,
    )
