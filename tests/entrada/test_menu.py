from pathlib import Path

import pytest

from financeiro.composicao import montar_sistema
from financeiro.entrada.menu import Menu


class Roteiro:

    def __init__(self, respostas: list[str]) -> None:
        self._respostas = list(respostas)

    def __call__(self, pergunta: str) -> str:
        if not self._respostas:
            raise EOFError
        return self._respostas.pop(0)


@pytest.fixture
def saida() -> list[str]:
    return []


def _rodar(respostas: list[str], saida: list[str]) -> None:
    sistema = montar_sistema("memoria", saida=saida.append)
    Menu(sistema, Roteiro(respostas), saida.append).executar()


def _texto(saida: list[str]) -> str:
    return "\n".join(saida)


def test_abrir_conta_e_listar(saida) -> None:
    _rodar(["1", "Carteira", "250,50", "2", "0"], saida)
    assert "#1 Carteira: saldo R$ 250,50" in _texto(saida)
    assert saida[-1] == "Ate mais!"


def test_registrar_lancamento_com_categoria_automatica(saida) -> None:
    _rodar(["1", "Carteira", "100", "3", "1", "Mercado Bom", "30", "03/08/2026", "d", "", "0"], saida)
    assert "[Alimentacao]" in _texto(saida)


def test_erro_do_dominio_vira_mensagem_e_o_menu_continua(saida) -> None:
    _rodar(["3", "7", "Mercado", "10", "03/08/2026", "d", "", "2", "0"], saida)
    texto = _texto(saida)
    assert "Nao foi possivel: Conta 7 nao encontrada" in texto
    assert "Nenhuma conta cadastrada." in texto


def test_entrada_mal_digitada_vira_mensagem(saida) -> None:
    _rodar(["1", "Carteira", "muito", "3", "1", "X", "10", "32/13/2026", "0"], saida)
    texto = _texto(saida)
    assert "'muito' nao e um numero" in texto
    assert "nao e uma data" in texto


def test_opcao_inexistente(saida) -> None:
    _rodar(["99", "0"], saida)
    assert "Opcao invalida." in saida


def test_fechar_periodo_e_tentar_lancar_nele(saida) -> None:
    _rodar(
        ["1", "Carteira", "0", "6", "1", "2026-08", "3", "1", "Padaria", "5", "10/08/2026", "d", "", "0"],
        saida,
    )
    texto = _texto(saida)
    assert "Periodo 2026-08: fechado" in texto
    assert "esta fechado e nao aceita lancamentos" in texto


def test_importar_arquivo_e_exportar_extrato(saida, tmp_path: Path) -> None:
    extrato = tmp_path / "alfa.txt"
    extrato.write_text("2026-08-03;Mercado;-100.0\n2026-08-05;Salario;2000.0\n", encoding="utf-8")
    destino = tmp_path / "extrato.html"
    _rodar(
        ["1", "Carteira", "0", "4", "1", "alfa", str(extrato), "8", "1", "2026-08", "9", "1", "2026-08", "html", str(destino), "0"],
        saida,
    )
    texto = _texto(saida)
    assert "Importacao concluida: 2 lancamento(s)" in texto
    assert "Resultado:   R$ 1.900,00" in texto
    assert "<table>" in destino.read_text(encoding="utf-8")


def test_arquivo_inexistente_vira_mensagem(saida, tmp_path: Path) -> None:
    _rodar(["1", "Carteira", "0", "4", "1", "beta", str(tmp_path / "nao_existe.txt"), "0"], saida)
    assert "Problema com o arquivo" in _texto(saida)


def test_simular_aplicacao(saida) -> None:
    _rodar(["10", "poupanca", "1000", "1", "12", "0"], saida)
    assert "Valor final: R$ 1.120,00" in _texto(saida)


def test_auditoria_da_sessao(saida) -> None:
    _rodar(["11", "1", "Carteira", "0", "11", "0"], saida)
    texto = _texto(saida)
    assert "Nada registrado nesta sessao." in texto
    assert "ContaAberta" in texto


def test_fim_da_entrada_encerra_o_menu(saida) -> None:
    _rodar([], saida)
    assert saida[-1] == "Ate mais!"


def test_corrigir_categoria(saida) -> None:
    _rodar(["1", "Carteira", "100", "3", "1", "Livraria", "30", "03/08/2026", "d", "", "12", "1", "Educacao", "0"], saida)
    texto = _texto(saida)
    assert "[Importado]" in texto
    assert "Atualizado:" in texto and "[Educacao]" in texto
