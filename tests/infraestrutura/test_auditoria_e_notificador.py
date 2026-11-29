from financeiro.infraestrutura.auditoria_em_memoria import RegistroAuditoriaEmMemoria
from financeiro.infraestrutura.notificador_console import NotificadorConsole


def test_auditoria_guarda_na_ordem() -> None:
    registro = RegistroAuditoriaEmMemoria()
    registro.registrar("A", {"x": 1})
    registro.registrar("B", {"x": 2})
    assert registro.listar() == [("A", {"x": 1}), ("B", {"x": 2})]


def test_auditoria_nao_deixa_alterar_o_que_ja_foi_registrado() -> None:
    registro = RegistroAuditoriaEmMemoria()
    dados = {"x": 1}
    registro.registrar("A", dados)
    dados["x"] = 99
    registro.listar()[0][1]["x"] = 50
    assert registro.listar() == [("A", {"x": 1})]


def test_notificador_escreve_na_saida_recebida() -> None:
    mensagens: list[str] = []
    NotificadorConsole(mensagens.append).notificar("oi")
    assert mensagens == ["[aviso] oi"]
