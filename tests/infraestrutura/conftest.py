from dataclasses import dataclass

import pytest

from financeiro.aplicacao.portas import UnidadeDeTrabalho
from financeiro.dominio.repositorios import RepositorioContas, RepositorioFechamentos, RepositorioLancamentos
from financeiro.infraestrutura.conexao_sqlite import abrir_conexao
from financeiro.infraestrutura.repositorios_memoria import (
    RepositorioContasEmMemoria,
    RepositorioFechamentosEmMemoria,
    RepositorioLancamentosEmMemoria,
)
from financeiro.infraestrutura.repositorios_sqlite import (
    RepositorioContasSQLite,
    RepositorioFechamentosSQLite,
    RepositorioLancamentosSQLite,
)
from financeiro.infraestrutura.unidade_de_trabalho import UnidadeDeTrabalhoEmMemoria, UnidadeDeTrabalhoSQLite


@dataclass
class Armazenamento:
    contas: RepositorioContas
    lancamentos: RepositorioLancamentos
    fechamentos: RepositorioFechamentos
    unidade_de_trabalho: UnidadeDeTrabalho


@pytest.fixture(params=["memoria", "sqlite"])
def armazenamento(request):
    if request.param == "memoria":
        contas = RepositorioContasEmMemoria()
        lancamentos = RepositorioLancamentosEmMemoria()
        fechamentos = RepositorioFechamentosEmMemoria(lancamentos)
        yield Armazenamento(contas, lancamentos, fechamentos, UnidadeDeTrabalhoEmMemoria(contas, lancamentos, fechamentos))
        return
    conexao = abrir_conexao(":memory:")
    lancamentos = RepositorioLancamentosSQLite(conexao)
    yield Armazenamento(
        RepositorioContasSQLite(conexao),
        lancamentos,
        RepositorioFechamentosSQLite(conexao, lancamentos),
        UnidadeDeTrabalhoSQLite(conexao),
    )
    conexao.close()
