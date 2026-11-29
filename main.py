import argparse

from financeiro.composicao import montar_sistema
from financeiro.entrada.cenario import executar_cenario
from financeiro.entrada.menu import Menu 


def ler_argumentos(argumentos: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Controle financeiro pessoal")
    parser.add_argument("--modo", choices=["cenario", "menu"], default="cenario")
    parser.add_argument("--armazenamento", choices=["sqlite", "memoria"], default="sqlite")
    parser.add_argument("--banco", default="financeiro.db", help="arquivo SQLite usado no modo sqlite")
    return parser.parse_args(argumentos)


def main(argumentos: list[str] | None = None) -> None:
    opcoes = ler_argumentos(argumentos)
    sistema = montar_sistema(opcoes.armazenamento, opcoes.banco)
    try:
        if opcoes.modo == "menu":
            Menu(sistema).executar()
        else:
            executar_cenario(sistema)
    finally:
        sistema.encerrar()


if __name__ == "__main__":
    main()
