import pytest

from financeiro.dominio.categoria import Categoria


class TestCategoria:

    def test_guarda_o_nome_sem_espacos_nas_pontas(self) -> None:
        assert Categoria("  Lazer ").nome == "Lazer"

    def test_nome_vazio_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            Categoria("")

    def test_categorias_com_o_mesmo_nome_sao_iguais(self) -> None:
        assert Categoria("Lazer") == Categoria("Lazer")
        assert Categoria("Lazer") != Categoria("Saude")

    def test_pode_ser_usada_em_conjunto(self) -> None:
        assert len({Categoria("Lazer"), Categoria("Lazer"), Categoria("Saude")}) == 2
