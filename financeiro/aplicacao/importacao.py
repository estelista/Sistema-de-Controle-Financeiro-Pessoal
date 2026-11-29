from financeiro.aplicacao.portas import BancoOrigem, BarramentoEventos, FabricaImportador, UnidadeDeTrabalho
from financeiro.dominio.categorizacao import RegraCategorizacao
from financeiro.dominio.eventos import ExtratoImportado, LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.periodo import periodo_de
from financeiro.dominio.repositorios import RepositorioContas, RepositorioFechamentos, RepositorioLancamentos


class ImportarExtrato:

    def __init__(
        self,
        contas: RepositorioContas,
        lancamentos: RepositorioLancamentos,
        fechamentos: RepositorioFechamentos,
        unidade_de_trabalho: UnidadeDeTrabalho,
        barramento: BarramentoEventos,
        fabrica_importador: FabricaImportador,
        categorizador: RegraCategorizacao,
    ) -> None:
        self._contas = contas
        self._lancamentos = lancamentos
        self._fechamentos = fechamentos
        self._unidade_de_trabalho = unidade_de_trabalho
        self._barramento = barramento
        self._fabrica_importador = fabrica_importador
        self._categorizador = categorizador

    def executar(self, conta_id: int, banco: BancoOrigem, linhas: list[str]) -> list[Lancamento]:
        linhas_lidas = self._fabrica_importador.criar(banco).importar(linhas)
        registrados: list[tuple[Lancamento, float]] = []
        with self._unidade_de_trabalho:
            conta = self._contas.obter(conta_id)
            for linha in linhas_lidas:
                fechamento = self._fechamentos.obter_por_periodo(conta_id, periodo_de(linha.data))
                if fechamento is not None:
                    fechamento.garantir_aberto()
                categoria = self._categorizador.categorizar(linha.descricao, linha.tipo)
                lancamento = Lancamento(linha.descricao, linha.valor, linha.data, categoria, linha.tipo, conta_id)
                conta.aplicar(lancamento)
                self._lancamentos.adicionar(lancamento)
                registrados.append((lancamento, conta.saldo))
            self._contas.atualizar(conta)
            self._unidade_de_trabalho.confirmar()
        for lancamento, saldo_apos in registrados:
            self._barramento.publicar(
                LancamentoRegistrado(
                    lancamento_id=lancamento.id,
                    conta_id=conta_id,
                    tipo=lancamento.tipo,
                    valor=lancamento.valor,
                    categoria=lancamento.categoria.nome,
                    saldo_apos=saldo_apos,
                )
            )
        self._barramento.publicar(ExtratoImportado(conta_id, banco.value, len(registrados)))
        return [lancamento for lancamento, _ in registrados]
