from collections.abc import Callable
from datetime import date
from pathlib import Path

from financeiro.aplicacao.portas import BancoOrigem, FormatoRelatorio
from financeiro.composicao import Sistema
from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.estrategia_rendimento import ModalidadeRendimento
from financeiro.entrada.formatacao import (
    formatar_conta,
    formatar_dinheiro,
    formatar_extrato,
    formatar_lancamento,
    formatar_periodo,
)

OPCOES = [
    ("1", "Abrir conta"),
    ("2", "Listar contas"),
    ("3", "Registrar lancamento"),
    ("4", "Importar extrato de banco (arquivo)"),
    ("5", "Listar lancamentos de uma conta"),
    ("6", "Fechar periodo"),
    ("7", "Reabrir periodo"),
    ("8", "Ver extrato de um periodo"),
    ("9", "Exportar extrato"),
    ("10", "Simular aplicacao"),
    ("11", "Ver auditoria desta sessao"),
    ("12", "Corrigir categoria de um lancamento"),
    ("0", "Sair"),
]


class EntradaInvalidaError(Exception):
    pass


class Menu:

    def __init__(
        self,
        sistema: Sistema,
        entrada: Callable[[str], str] = input,
        saida: Callable[[str], None] = print,
    ) -> None:
        self._sistema = sistema
        self._entrada = entrada
        self._saida = saida
        self._acoes = {
            "1": self._abrir_conta,
            "2": self._listar_contas,
            "3": self._registrar_lancamento,
            "4": self._importar_extrato,
            "5": self._listar_lancamentos,
            "6": self._fechar_periodo,
            "7": self._reabrir_periodo,
            "8": self._ver_extrato,
            "9": self._exportar_extrato,
            "10": self._simular_aplicacao,
            "11": self._ver_auditoria,
            "12": self._recategorizar_lancamento,
        }

    def executar(self) -> None:
        while True:
            self._saida("")
            for codigo, descricao in OPCOES:
                self._saida(f"{codigo:>2}) {descricao}")
            try:
                escolha = self._entrada("Opcao: ").strip()
            except EOFError:
                escolha = "0"
            if escolha == "0":
                self._saida("Ate mais!")
                return
            acao = self._acoes.get(escolha)
            if acao is None:
                self._saida("Opcao invalida.")
                continue
            self._executar_com_seguranca(acao)

    def _executar_com_seguranca(self, acao: Callable[[], None]) -> None:
        try:
            acao()
        except (ErroDeDominio, EntradaInvalidaError) as erro:
            self._saida(f"Nao foi possivel: {erro}")
        except ValueError as erro:
            self._saida(f"Dado invalido: {erro}")
        except OSError as erro:
            self._saida(f"Problema com o arquivo: {erro}")

    def _perguntar(self, pergunta: str) -> str:
        return self._entrada(f"{pergunta}: ").strip()

    def _perguntar_numero(self, pergunta: str) -> float:
        texto = self._perguntar(pergunta).replace(",", ".")
        try:
            return float(texto)
        except ValueError:
            raise EntradaInvalidaError(f"'{texto}' nao e um numero") from None

    def _perguntar_inteiro(self, pergunta: str) -> int:
        texto = self._perguntar(pergunta)
        if not texto.isdigit():
            raise EntradaInvalidaError(f"'{texto}' nao e um numero inteiro")
        return int(texto)

    def _perguntar_data(self, pergunta: str) -> date:
        texto = self._perguntar(f"{pergunta} (dd/mm/aaaa)")
        try:
            dia, mes, ano = (int(parte) for parte in texto.split("/"))
            return date(ano, mes, dia)
        except ValueError:
            raise EntradaInvalidaError(f"'{texto}' nao e uma data no formato dd/mm/aaaa") from None

    def _perguntar_opcao(self, pergunta: str, opcoes: dict[str, object]):
        texto = self._perguntar(f"{pergunta} ({'/'.join(opcoes)})").lower()
        if texto not in opcoes:
            raise EntradaInvalidaError(f"escolha uma das opcoes: {', '.join(opcoes)}")
        return opcoes[texto]

    def _abrir_conta(self) -> None:
        nome = self._perguntar("Nome da conta")
        saldo = self._perguntar_numero("Saldo inicial")
        conta = self._sistema.abrir_conta.executar(nome, saldo)
        self._saida(f"Conta aberta: {formatar_conta(conta)}")

    def _listar_contas(self) -> None:
        contas = self._sistema.listar_contas.executar()
        if not contas:
            self._saida("Nenhuma conta cadastrada.")
        for conta in contas:
            self._saida(formatar_conta(conta))

    def _registrar_lancamento(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        descricao = self._perguntar("Descricao")
        valor = self._perguntar_numero("Valor")
        data = self._perguntar_data("Data")
        tipo = self._perguntar_opcao("Tipo", {"d": "debito", "c": "credito"})
        categoria = self._perguntar("Categoria (vazio para categorizar automaticamente)")
        lancamento = self._sistema.registrar_lancamento.executar(conta_id, descricao, valor, data, tipo, categoria or None)
        self._saida(f"Registrado: {formatar_lancamento(lancamento)}")

    def _importar_extrato(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        banco = self._perguntar_opcao("Banco", {"alfa": BancoOrigem.ALFA, "beta": BancoOrigem.BETA})
        caminho = self._perguntar("Caminho do arquivo")
        linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
        lancamentos = self._sistema.importar_extrato.executar(conta_id, banco, linhas)
        for lancamento in lancamentos:
            self._saida(formatar_lancamento(lancamento))

    def _listar_lancamentos(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        periodo = self._perguntar("Periodo AAAA-MM (vazio para todos)")
        lancamentos = self._sistema.listar_lancamentos.executar(conta_id, periodo or None)
        if not lancamentos:
            self._saida("Nenhum lancamento.")
        for lancamento in lancamentos:
            self._saida(formatar_lancamento(lancamento))

    def _fechar_periodo(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        periodo = self._perguntar("Periodo AAAA-MM")
        self._saida(formatar_periodo(self._sistema.fechar_periodo.executar(conta_id, periodo)))

    def _reabrir_periodo(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        periodo = self._perguntar("Periodo AAAA-MM")
        self._saida(formatar_periodo(self._sistema.reabrir_periodo.executar(conta_id, periodo)))

    def _ver_extrato(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        periodo = self._perguntar("Periodo AAAA-MM")
        self._saida(formatar_periodo(self._sistema.consultar_periodo.executar(conta_id, periodo)))
        self._saida(formatar_extrato(self._sistema.gerar_extrato.executar(conta_id, periodo)))

    def _exportar_extrato(self) -> None:
        conta_id = self._perguntar_inteiro("Numero da conta")
        periodo = self._perguntar("Periodo AAAA-MM")
        formato = self._perguntar_opcao("Formato", {f.value: f for f in FormatoRelatorio})
        caminho = self._perguntar("Arquivo de saida")
        destino = self._sistema.exportar_extrato.executar(conta_id, periodo, formato, caminho)
        self._saida(f"Extrato salvo em {destino}")

    def _simular_aplicacao(self) -> None:
        modalidade = self._perguntar_opcao("Modalidade", {m.value: m for m in ModalidadeRendimento})
        valor = self._perguntar_numero("Valor aplicado")
        taxa = self._perguntar_numero("Taxa mensal em % (ex.: 0,8)")
        meses = self._perguntar_inteiro("Meses")
        resultado = self._sistema.simular_aplicacao.executar(
            f"Simulacao {modalidade.value}", valor, meses, modalidade, taxa / 100
        )
        self._saida(
            f"Valor final: {formatar_dinheiro(resultado.valor_final)} "
            f"(rendimento {formatar_dinheiro(resultado.rendimento)})"
        )

    def _ver_auditoria(self) -> None:
        registros = self._sistema.consultar_auditoria.executar()
        if not registros:
            self._saida("Nada registrado nesta sessao.")
        for nome, dados in registros:
            self._saida(f"{nome}: {dados}")

    def _recategorizar_lancamento(self) -> None:
        lancamento_id = self._perguntar_inteiro("Numero do lancamento")
        categoria = self._perguntar("Nova categoria")
        lancamento = self._sistema.recategorizar_lancamento.executar(lancamento_id, categoria)
        self._saida(f"Atualizado: {formatar_lancamento(lancamento)}")
