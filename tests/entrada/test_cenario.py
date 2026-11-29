from financeiro.composicao import montar_sistema
from financeiro.entrada.cenario import executar_cenario
from main import main


def test_cenario_em_memoria_roda_a_primeira_execucao() -> None:
    saida: list[str] = []
    sistema = montar_sistema("memoria", saida=saida.append)
    executar_cenario(sistema, saida.append)
    texto = "\n".join(saida)
    assert "primeira execucao" in texto
    assert "[Moradia]" in texto
    assert "Periodo 2026-08: fechado (7 lancamentos)" in texto
    assert "PeriodoFechado" in texto


def test_cenario_rodado_duas_vezes_no_sqlite_encontra_os_dados(tmp_path) -> None:
    caminho = str(tmp_path / "f.db")
    for _ in range(2):
        saida: list[str] = []
        sistema = montar_sistema("sqlite", caminho, saida=saida.append)
        executar_cenario(sistema, saida.append)
        sistema.encerrar()
    texto = "\n".join(saida)
    assert "dados encontrados" in texto
    assert "Conta recuperada: #1 Carteira: saldo R$ 3.072,05" in texto
    assert "Recusado: O periodo 2026-08 esta fechado" in texto


def test_main_roda_o_cenario_com_os_argumentos(tmp_path, capsys) -> None:
    main(["--banco", str(tmp_path / "main.db")])
    main(["--banco", str(tmp_path / "main.db")])
    assert "dados encontrados" in capsys.readouterr().out


def test_main_em_memoria_nao_cria_arquivo(tmp_path, capsys, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    main(["--armazenamento", "memoria"])
    assert "primeira execucao" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == []


def test_execucao_anterior_interrompida_e_tratada_sem_lancar_no_periodo_aberto(tmp_path) -> None:
    caminho = str(tmp_path / "f.db")
    interrompido = montar_sistema("sqlite", caminho, saida=lambda _: None)
    conta = interrompido.abrir_conta.executar("Carteira", 1000.0)
    interrompido.encerrar()

    saida: list[str] = []
    sistema = montar_sistema("sqlite", caminho, saida=saida.append)
    executar_cenario(sistema, saida.append)
    texto = "\n".join(saida)

    assert "ainda esta aberto" in texto
    assert "Periodo 2026-08: fechado (0 lancamentos)" in texto
    assert sistema.listar_lancamentos.executar(conta.id) == []
    sistema.encerrar()
