from financeiro.aplicacao.portas import BarramentoEventos, UnidadeDeTrabalho
from financeiro.dominio.conta import Conta
from financeiro.dominio.eventos import ContaAberta
from financeiro.dominio.repositorios import RepositorioContas


class AbrirConta:

    def __init__(
        self,
        contas: RepositorioContas,
        unidade_de_trabalho: UnidadeDeTrabalho,
        barramento: BarramentoEventos,
    ) -> None:
        self._contas = contas
        self._unidade_de_trabalho = unidade_de_trabalho
        self._barramento = barramento

    def executar(self, nome: str, saldo_inicial: float = 0.0) -> Conta:
        with self._unidade_de_trabalho:
            conta = Conta(nome, saldo_inicial)
            self._contas.adicionar(conta)
            self._unidade_de_trabalho.confirmar()
        self._barramento.publicar(ContaAberta(conta.id, conta.nome, conta.saldo))
        return conta


class ConsultarConta:

    def __init__(self, contas: RepositorioContas) -> None:
        self._contas = contas

    def executar(self, conta_id: int) -> Conta:
        return self._contas.obter(conta_id)


class ListarContas:

    def __init__(self, contas: RepositorioContas) -> None:
        self._contas = contas

    def executar(self) -> list[Conta]:
        return self._contas.listar()
