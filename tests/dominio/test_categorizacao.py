import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.categorizacao import (
    NenhumaRegraCategorizouError,
    RegraCategorizacao,
    RegraPadrao,
    RegraPorPalavraChave,
    RegraPorTipo,
    montar_cadeia,
)


class RegraQueAnota(RegraCategorizacao):

    def __init__(self, nome: str, consultadas: list[str]) -> None:
        super().__init__()
        self._nome = nome
        self._consultadas = consultadas

    def _tentar(self, descricao: str, tipo: str) -> Categoria | None:
        self._consultadas.append(self._nome)
        return None


@pytest.fixture
def cadeia() -> RegraCategorizacao:
    return montar_cadeia(
        [
            RegraPorPalavraChave(Categoria("Salario"), ["salario"]),
            RegraPorPalavraChave(Categoria("Alimentacao"), ["mercado", "padaria"]),
            RegraPorTipo("credito", Categoria("Outras receitas")),
            RegraPadrao(Categoria("Importado")),
        ]
    )


class TestRegrasSozinhas:

    def test_palavra_chave_ignora_maiusculas_e_acentos(self) -> None:
        regra = RegraPorPalavraChave(Categoria("Saude"), ["farmacia"])
        assert regra.categorizar("FARMÁCIA São João", "debito") == Categoria("Saude")

    def test_palavra_chave_sem_palavras_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            RegraPorPalavraChave(Categoria("Saude"), [])

    def test_regra_por_tipo_so_responde_ao_seu_tipo(self) -> None:
        regra = RegraPorTipo("credito", Categoria("Receitas"))
        regra.encadear(RegraPadrao(Categoria("Outros")))
        assert regra.categorizar("Qualquer", "credito") == Categoria("Receitas")
        assert regra.categorizar("Qualquer", "debito") == Categoria("Outros")

    def test_regra_padrao_sempre_responde(self) -> None:
        assert RegraPadrao(Categoria("Importado")).categorizar("xyz", "debito") == Categoria("Importado")


class TestCadeia:

    def test_primeira_regra_que_reconhece_decide(self, cadeia) -> None:
        assert cadeia.categorizar("Mercado Bom Preco", "debito") == Categoria("Alimentacao")

    def test_ordem_importa_palavra_chave_vence_o_tipo(self, cadeia) -> None:
        assert cadeia.categorizar("Salario ACME", "credito") == Categoria("Salario")

    def test_credito_desconhecido_cai_na_regra_por_tipo(self, cadeia) -> None:
        assert cadeia.categorizar("Pix recebido", "credito") == Categoria("Outras receitas")

    def test_debito_desconhecido_cai_na_regra_padrao(self, cadeia) -> None:
        assert cadeia.categorizar("Livraria", "debito") == Categoria("Importado")

    def test_cadeia_para_na_primeira_resposta(self) -> None:
        consultadas: list[str] = []
        primeira = montar_cadeia(
            [
                RegraQueAnota("a", consultadas),
                RegraPorPalavraChave(Categoria("Alimentacao"), ["mercado"]),
                RegraQueAnota("depois", consultadas),
                RegraPadrao(Categoria("Importado")),
            ]
        )
        primeira.categorizar("Mercado", "debito")
        assert consultadas == ["a"]

    def test_nova_regra_entra_sem_mexer_nas_outras(self) -> None:
        class RegraDeInvestimento(RegraCategorizacao):
            def _tentar(self, descricao: str, tipo: str) -> Categoria | None:
                return Categoria("Investimento") if "cdb" in descricao.lower() else None

        cadeia = montar_cadeia([RegraDeInvestimento(), RegraPadrao(Categoria("Importado"))])
        assert cadeia.categorizar("Aplicacao CDB", "debito") == Categoria("Investimento")

    def test_cadeia_sem_regra_final_falha_de_forma_clara(self) -> None:
        cadeia = montar_cadeia([RegraPorPalavraChave(Categoria("Alimentacao"), ["mercado"])])
        with pytest.raises(NenhumaRegraCategorizouError):
            cadeia.categorizar("Livraria", "debito")

    def test_cadeia_vazia_lanca_erro(self) -> None:
        with pytest.raises(ValueError):
            montar_cadeia([])

    def test_encadear_devolve_a_proxima_para_encadear_em_sequencia(self) -> None:
        primeira = RegraPorPalavraChave(Categoria("Alimentacao"), ["mercado"])
        primeira.encadear(RegraPorTipo("credito", Categoria("Receitas"))).encadear(RegraPadrao(Categoria("Outros")))
        assert primeira.categorizar("Pix", "credito") == Categoria("Receitas")
        assert primeira.categorizar("Pix", "debito") == Categoria("Outros")
