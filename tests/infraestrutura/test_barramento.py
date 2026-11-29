import pytest

from financeiro.dominio.eventos import ContaAberta, EventoDeDominio, LancamentoRegistrado
from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria


class Gravador:

    def __init__(self) -> None:
        self.recebidos: list[EventoDeDominio] = []

    def __call__(self, evento: EventoDeDominio) -> None:
        self.recebidos.append(evento)


class ManipuladorQueQuebra:

    def __call__(self, evento: EventoDeDominio) -> None:
        raise RuntimeError("servico de alerta fora do ar")


EVENTO = ContaAberta(1, "Carteira", 0.0)


def test_entrega_o_evento_a_quem_se_inscreveu() -> None:
    barramento = BarramentoEmMemoria()
    gravador = Gravador()
    barramento.inscrever(ContaAberta, gravador)
    barramento.publicar(EVENTO)
    assert gravador.recebidos == [EVENTO]


def test_varios_manipuladores_recebem_o_mesmo_evento_na_ordem_de_inscricao() -> None:
    barramento = BarramentoEmMemoria()
    ordem: list[str] = []
    barramento.inscrever(ContaAberta, lambda e: ordem.append("primeiro"))
    barramento.inscrever(ContaAberta, lambda e: ordem.append("segundo"))
    barramento.publicar(EVENTO)
    assert ordem == ["primeiro", "segundo"]


def test_so_entrega_ao_tipo_exato() -> None:
    barramento = BarramentoEmMemoria()
    gravador = Gravador()
    barramento.inscrever(LancamentoRegistrado, gravador)
    barramento.inscrever(EventoDeDominio, gravador)
    barramento.publicar(EVENTO)
    assert gravador.recebidos == []


def test_publicar_sem_inscritos_nao_faz_nada() -> None:
    BarramentoEmMemoria().publicar(EVENTO)


def test_sem_politica_de_falha_o_erro_propaga() -> None:
    barramento = BarramentoEmMemoria()
    barramento.inscrever(ContaAberta, ManipuladorQueQuebra())
    with pytest.raises(RuntimeError):
        barramento.publicar(EVENTO)


def test_com_politica_de_falha_isola_e_os_outros_continuam() -> None:
    falhas: list[tuple] = []
    barramento = BarramentoEmMemoria(ao_falhar=lambda evento, manipulador, erro: falhas.append((evento, manipulador, erro)))
    quebra = ManipuladorQueQuebra()
    gravador = Gravador()
    barramento.inscrever(ContaAberta, quebra)
    barramento.inscrever(ContaAberta, gravador)

    barramento.publicar(EVENTO)

    assert gravador.recebidos == [EVENTO]
    [(evento, manipulador, erro)] = falhas
    assert evento == EVENTO
    assert manipulador is quebra
    assert isinstance(erro, RuntimeError)
