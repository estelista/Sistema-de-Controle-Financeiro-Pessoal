from datetime import date

from financeiro.aplicacao.portas import BancoOrigem, FabricaImportador, Importador, LinhaExtrato


def _linhas_validas(linhas: list[str]):
    for numero, linha in enumerate(linhas, start=1):
        linha = linha.strip()
        if linha:
            yield numero, linha


class ImportadorBancoAlfa(Importador):

    def importar(self, linhas: list[str]) -> list[LinhaExtrato]:
        resultado = []
        for numero, linha in _linhas_validas(linhas):
            try:
                data_str, descricao, valor_str = linha.split(";")
                valor = float(valor_str)
                data = date.fromisoformat(data_str)
            except ValueError as erro:
                raise ValueError(f"Linha {numero} do Banco Alfa invalida: {linha!r}") from erro
            tipo = "credito" if valor >= 0 else "debito"
            resultado.append(LinhaExtrato(descricao.strip(), abs(valor), data, tipo))
        return resultado


class ImportadorBancoBeta(Importador):

    def importar(self, linhas: list[str]) -> list[LinhaExtrato]:
        resultado = []
        for numero, linha in _linhas_validas(linhas):
            try:
                descricao, data_str, tipo_letra, valor_str = linha.split(",")
                valor = float(valor_str)
                data = date.fromisoformat(data_str)
            except ValueError as erro:
                raise ValueError(f"Linha {numero} do Banco Beta invalida: {linha!r}") from erro
            if tipo_letra.strip().upper() not in ("D", "C"):
                raise ValueError(f"Linha {numero} do Banco Beta com tipo desconhecido: {tipo_letra!r}")
            tipo = "debito" if tipo_letra.strip().upper() == "D" else "credito"
            resultado.append(LinhaExtrato(descricao.strip(), valor, data, tipo))
        return resultado


class CriadorImportador(FabricaImportador):

    def criar(self, banco: BancoOrigem) -> Importador:
        if banco == BancoOrigem.ALFA:
            return ImportadorBancoAlfa()
        if banco == BancoOrigem.BETA:
            return ImportadorBancoBeta()
        raise ValueError(f"Banco de origem desconhecido: {banco}")
