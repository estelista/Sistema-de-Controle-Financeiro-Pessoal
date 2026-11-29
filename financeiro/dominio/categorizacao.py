import unicodedata
from abc import ABC, abstractmethod

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.erros import ErroDeDominio


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sem_acento.lower().strip()


class NenhumaRegraCategorizouError(ErroDeDominio):
    pass


class RegraCategorizacao(ABC):

    def __init__(self) -> None:
        self._proxima: RegraCategorizacao | None = None

    def encadear(self, proxima: "RegraCategorizacao") -> "RegraCategorizacao":
        self._proxima = proxima
        return proxima

    def categorizar(self, descricao: str, tipo: str) -> Categoria:
        categoria = self._tentar(descricao, tipo)
        if categoria is not None:
            return categoria
        if self._proxima is None:
            raise NenhumaRegraCategorizouError(
                f"Nenhuma regra da cadeia categorizou '{descricao}'; falta uma regra final"
            )
        return self._proxima.categorizar(descricao, tipo)

    @abstractmethod
    def _tentar(self, descricao: str, tipo: str) -> Categoria | None:
        ...


class RegraPorPalavraChave(RegraCategorizacao):

    def __init__(self, categoria: Categoria, palavras: list[str]) -> None:
        super().__init__()
        if not palavras:
            raise ValueError("Regra por palavra-chave precisa de ao menos uma palavra")
        self._categoria = categoria
        self._palavras = [normalizar(p) for p in palavras]

    def _tentar(self, descricao: str, tipo: str) -> Categoria | None:
        texto = normalizar(descricao)
        if any(palavra in texto for palavra in self._palavras):
            return self._categoria
        return None


class RegraPorTipo(RegraCategorizacao):

    def __init__(self, tipo: str, categoria: Categoria) -> None:
        super().__init__()
        self._tipo = tipo
        self._categoria = categoria

    def _tentar(self, descricao: str, tipo: str) -> Categoria | None:
        if tipo == self._tipo:
            return self._categoria
        return None


class RegraPadrao(RegraCategorizacao):

    def __init__(self, categoria: Categoria) -> None:
        super().__init__()
        self._categoria = categoria

    def _tentar(self, descricao: str, tipo: str) -> Categoria | None:
        return self._categoria


def montar_cadeia(regras: list[RegraCategorizacao]) -> RegraCategorizacao:
    if not regras:
        raise ValueError("A cadeia precisa de ao menos uma regra")
    for atual, proxima in zip(regras, regras[1:]):
        atual.encadear(proxima)
    return regras[0]
