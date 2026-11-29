class Categoria:

    def __init__(self, nome: str) -> None:
        nome = nome.strip()
        if not nome:
            raise ValueError("Nome da categoria nao pode ser vazio")
        self._nome = nome

    @property
    def nome(self) -> str:
        return self._nome

    def __eq__(self, outra: object) -> bool:
        return isinstance(outra, Categoria) and outra.nome == self._nome

    def __hash__(self) -> int:
        return hash(self._nome)

    def __repr__(self) -> str:
        return f"Categoria({self._nome!r})"
