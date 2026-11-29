from datetime import date

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.erros import IdentidadeJaAtribuidaError
from financeiro.dominio.periodo import periodo_de


class Lancamento:

    TIPOS_VALIDOS = ("debito", "credito")

    def __init__(
        self,
        descricao: str,
        valor: float,
        data: date,
        categoria: Categoria,
        tipo: str,
        conta_id: int | None = None,
    ) -> None:
        if not descricao.strip():
            raise ValueError("Descricao do lancamento nao pode ser vazia")
        if valor <= 0:
            raise ValueError("Valor do lancamento deve ser positivo")
        if tipo not in self.TIPOS_VALIDOS:
            raise ValueError(f"Tipo deve ser um de {self.TIPOS_VALIDOS}")
        self._id: int | None = None
        self._descricao = descricao.strip()
        self._valor = valor
        self._data = data
        self._categoria = categoria
        self._tipo = tipo
        self._conta_id = conta_id

    @classmethod
    def reconstituir(
        cls,
        id: int,
        descricao: str,
        valor: float,
        data: date,
        categoria: Categoria,
        tipo: str,
        conta_id: int | None,
    ) -> "Lancamento":
        lancamento = cls(descricao, valor, data, categoria, tipo, conta_id)
        lancamento.atribuir_id(id)
        return lancamento

    @property
    def id(self) -> int | None:
        return self._id

    def atribuir_id(self, id: int) -> None:
        if self._id is not None:
            raise IdentidadeJaAtribuidaError(f"Lancamento ja possui id {self._id}")
        self._id = id

    @property
    def descricao(self) -> str:
        return self._descricao

    @property
    def valor(self) -> float:
        return self._valor

    @property
    def data(self) -> date:
        return self._data

    @property
    def periodo(self) -> str:
        return periodo_de(self._data)

    @property
    def categoria(self) -> Categoria:
        return self._categoria

    @property
    def tipo(self) -> str:
        return self._tipo

    @property
    def conta_id(self) -> int | None:
        return self._conta_id

    def eh_debito(self) -> bool:
        return self._tipo == "debito"

    def eh_credito(self) -> bool:
        return self._tipo == "credito"

    def recategorizar(self, categoria: Categoria) -> None:
        self._categoria = categoria
