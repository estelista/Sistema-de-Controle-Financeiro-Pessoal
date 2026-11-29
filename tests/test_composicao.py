from datetime import date

import pytest

from financeiro.composicao import montar_categorizador, montar_sistema
from financeiro.dominio.categoria import Categoria


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
def test_monta_o_sistema_nas_duas_configuracoes(armazenamento, tmp_path) -> None:
    mensagens: list[str] = []
    sistema = montar_sistema(armazenamento, str(tmp_path / "f.db"), saida=mensagens.append)
    conta = sistema.abrir_conta.executar("Carteira", 100.0)
    sistema.registrar_lancamento.executar(conta.id, "Aluguel", 1500.0, date(2026, 8, 1), "debito")

    assert sistema.consultar_conta.executar(conta.id).saldo == -1400.0
    assert any("negativa" in m for m in mensagens)
    assert any("Gasto alto" in m for m in mensagens)
    assert [nome for nome, _ in sistema.consultar_auditoria.executar()] == ["ContaAberta", "LancamentoRegistrado"]
    sistema.encerrar()


def test_armazenamento_desconhecido() -> None:
    with pytest.raises(ValueError):
        montar_sistema("postgres")


@pytest.mark.parametrize(
    "descricao, tipo, esperada",
    [
        ("Salario ACME", "credito", "Salario"),
        ("Padaria do Ze", "debito", "Alimentacao"),
        ("Posto Shell", "debito", "Transporte"),
        ("Condominio", "debito", "Moradia"),
        ("Drogaria", "debito", "Saude"),
        ("Pix recebido", "credito", "Outras receitas"),
        ("Cinema", "debito", "Importado"),
    ],
)
def test_cadeia_padrao_do_sistema(descricao: str, tipo: str, esperada: str) -> None:
    assert montar_categorizador().categorizar(descricao, tipo) == Categoria(esperada)
