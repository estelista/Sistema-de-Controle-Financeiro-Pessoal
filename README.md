# Sistema de Controle Financeiro Pessoal - Entrega Final (Parte 4)

Entrega final do projeto financeiro de POO II. Esta parte junta os requisitos
do módulo 5 (identidade, repositórios, SQLite, casos de uso, camadas e testes
de arquitetura) com os do módulo 6 (eventos de domínio, barramento, decisão
sobre falhas, ponto de entrada) e um padrão do catálogo do bônus, o **Chain of
Responsibility**, usado para categorizar lançamentos automaticamente.

## Como executar

Criar e ativar o ambiente virtual e instalar as dependências.

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No Linux, usar `python3` no lugar de `python` nos comandos abaixo (ou só
`python` com o ambiente virtual ativado).

### Testes

```
pytest -v
```

Resultado esperado: `280 passed, 1 xfailed`. O `xfailed` é proposital: é um
teste marcado com `xfail(strict=True)` que deixa visível uma dívida conhecida
(dinheiro guardado como `float`, explicado em "Dívidas conhecidas").

### Rodando o sistema

```
python main.py
```

Roda o cenário fixo usando SQLite (o arquivo `financeiro.db` é criado na pasta
atual). Na primeira vez, o cenário abre uma conta, registra um aluguel sem
categoria, importa um extrato do Banco Alfa, fecha o mês de agosto e mostra o
extrato e a auditoria.

**Para ver a persistência, basta rodar o mesmo comando de novo.** Na segunda
execução o cenário encontra a conta no banco, mostra o saldo e o status do
período que ficaram gravados, e tenta lançar em agosto, que já está fechado. O
lançamento é recusado.

Para começar do zero, apagar o arquivo `financeiro.db`.

Outras formas:

```
python main.py --modo menu
python main.py --armazenamento memoria
python main.py --modo menu --armazenamento memoria
python main.py --banco outro_arquivo.db
```

No menu, a opção 4 importa um extrato de arquivo. A pasta `exemplos/` tem um
arquivo de cada banco: `exemplos/extrato_alfa.txt` e `exemplos/extrato_beta.txt`
(ambos de setembro, para não esbarrar no agosto fechado pelo cenário).

## Estrutura

```
main.py                         ponto de partida: lê os argumentos e chama a entrada
financeiro/
    composicao.py               raiz de composição: monta o sistema (memória ou SQLite)
    dominio/                    entidades, regras, eventos e contratos dos repositórios
        conta.py  lancamento.py  categoria.py  fechamento.py  periodo.py
        conciliacao.py  extrato.py  aplicacao_financeira.py
        estrategia_rendimento.py  estrategia_correcao.py
        categorizacao.py        Chain of Responsibility (padrão do bônus)
        eventos.py  erros.py  repositorios.py
    aplicacao/                  casos de uso, portas (contratos) e manipuladores de eventos
        contas.py  lancamentos.py  importacao.py  fechamentos.py
        relatorios.py  simulacao.py  auditoria.py
        portas.py  manipuladores.py
    infraestrutura/             adaptadores: memória, SQLite, barramento, arquivos, console
        repositorios_memoria.py  repositorios_sqlite.py  conexao_sqlite.py
        unidade_de_trabalho.py  barramento_em_memoria.py  auditoria_em_memoria.py
        notificador_console.py  importadores.py  exportadores.py
    entrada/                    interface de uso: cenário fixo e menu de terminal
        cenario.py  menu.py  formatacao.py
tests/
    dominio/  aplicacao/  infraestrutura/  entrada/
    test_arquitetura.py  test_composicao.py
exemplos/
```

### Regra de dependência

| Camada | Pode importar | Não pode importar |
|---|---|---|
| `dominio` | só `dominio` | qualquer outra camada, `sqlite3` |
| `aplicacao` | `dominio` | `infraestrutura`, `entrada`, `sqlite3` |
| `infraestrutura` | `dominio`, `aplicacao` | `entrada` |
| `entrada` | `dominio`, `aplicacao`, `composicao` | `infraestrutura` |

`composicao.py` é o único módulo fora das camadas e é o único que conhece todas
elas. O `tests/test_arquitetura.py` verifica isso lendo os imports com `ast`
(sem executar o código) e tem cinco regras: cada camada só importa o que a
tabela permite; domínio e aplicação não importam biblioteca de persistência;
não existe import relativo (que escaparia da verificação); fora das camadas só
existe a raiz de composição; e o pacote só tem as quatro pastas conhecidas.

## O caminho de um lançamento

Do menu até o último manipulador, quando a pessoa escolhe "Registrar
lançamento":

1. `entrada/menu.py` pergunta conta, descrição, valor, data e tipo. Converte o
   texto digitado (`"30"`, `"03/08/2026"`, `"d"`) para os tipos certos e chama
   `sistema.registrar_lancamento.executar(...)`. O menu não conhece nenhuma
   entidade por dentro, só chama o caso de uso.
2. `aplicacao/lancamentos.py`, `RegistrarLancamento`, abre a unidade de
   trabalho e busca a conta pelo repositório (`ContaNaoEncontradaError` se não
   existir).
3. Pergunta ao repositório de fechamentos se o mês já tem fechamento. Se tiver,
   o próprio `Fechamento` decide com `garantir_aberto()` (`PeriodoFechadoError`
   se estiver fechado).
4. Se a categoria veio vazia, a **cadeia de regras** decide qual é.
5. Cria o `Lancamento` (que valida valor, tipo e descrição) e chama
   `conta.aplicar(lancamento)`: é a `Conta` que decide se debita ou credita.
6. Salva o lançamento, atualiza a conta e confirma a unidade de trabalho. No
   SQLite isso é um `commit`; se qualquer passo anterior falhar, é um
   `rollback` e nada fica gravado.
7. Só depois de confirmar, publica `LancamentoRegistrado` no barramento.
8. O barramento entrega o evento, na ordem de inscrição, a três manipuladores
   independentes: `RegistrarNaAuditoria`, `AlertarSaldoNegativo` e
   `AlertarGastoAlto`. Se um deles falhar, a falha é registrada na auditoria e
   os outros continuam.
9. O caso de uso devolve o lançamento, e o menu mostra a linha formatada. Se
   algo deu errado no caminho, o `_executar_com_seguranca` do menu transforma a
   exceção numa mensagem (`Nao foi possivel: ...`) e o menu continua.

## O que mudou desde a parte 3

- **Camadas.** As classes saíram da pasta única e foram para `dominio/`,
  `aplicacao/` e `infraestrutura/`. Entrou a pasta `entrada/`.
- **Identidade.** `Conta`, `Lancamento` e `Fechamento` ganharam `id`. Nascem
  com `id = None`, o repositório atribui o id uma única vez
  (`atribuir_id`, que recusa uma segunda atribuição) e o `reconstituir` monta o
  objeto a partir do que está gravado, passando pelas mesmas validações.
- **O lançamento sabe de qual conta é** (`conta_id`). Sem isso não daria para
  consultar "os lançamentos de agosto desta conta".
- **`ServicoLancamento` e `ServicoImportacao` viraram casos de uso**
  (`RegistrarLancamento` e `ImportarExtrato`), um por intenção, ao lado de
  `AbrirConta`, `FecharPeriodo`, `ReabrirPeriodo`, `RecategorizarLancamento`,
  `GerarExtrato`, `ExportarExtrato`, `SimularAplicacao` e das consultas.
- **A decisão de debitar ou creditar foi para o domínio** (`Conta.aplicar`).
  Na parte 3 esse `if` ficava no serviço; agora o caso de uso só orquestra.
- **O `Fechamento` ganhou ciclo de vida**: nasce `ABERTO`, pode ser fechado,
  pode ser reaberto, e fechar duas vezes ou reabrir o que está aberto é
  `TransicaoInvalidaError`. Período fechado não aceita lançamento novo nem
  troca de categoria. Ele também passou a recusar lançamento de outro mês ou de
  outra conta.
- **O contrato do importador mudou de lugar** (de infraestrutura para
  `aplicacao/portas.py`) e o importador agora devolve `LinhaExtrato`, não
  `Lancamento`. Explico o motivo na pergunta sobre violações de arquitetura.
- **Saiu o `Leitor` (CSV e OFX).** Ele lia arquivos e já devolvia lançamentos
  com categoria, o que duplicava o importador. Ler o arquivo virou tarefa da
  entrada (o menu lê as linhas) e interpretar as linhas continua sendo do
  importador de cada banco.
- **`Aplicacao` (o investimento) virou `AplicacaoFinanceira`**, porque
  `aplicacao` agora é o nome de uma camada e os dois nomes juntos confundiam.
- **Os exemplos `if __name__ == "__main__"` no fim de cada arquivo saíram.**
  O `main.py` com o cenário e o menu ocupa esse papel.

## Respostas do módulo 5

### Que consultas o repositório oferece além de `obter` e `listar`? Por que fazem parte do contrato?

- `RepositorioContas.buscar_por_nome(nome)`
- `RepositorioLancamentos.listar_por_conta(conta_id)` e
  `listar_por_periodo(conta_id, periodo)`
- `RepositorioFechamentos.obter_por_periodo(conta_id, periodo)`

Cada uma existe porque um caso de uso precisa dela: o extrato e o fechamento
pedem "os lançamentos de agosto da Carteira", e registrar um lançamento precisa
saber "agosto já foi fechado?". Elas estão no contrato, escritas na linguagem do
domínio (conta, período), para que o caso de uso diga **o que** quer, e não
como achar. Sem elas, o caso de uso teria que chamar `listar()` e filtrar na
mão, o que no SQLite traria a tabela inteira para a memória. No SQLite o
`listar_por_periodo` vira um `WHERE` com índice em `(conta_id, data)`; na
memória, um filtro na lista. O caso de uso não sabe a diferença.

### O que decidi não persistir e por quê?

Persisto **contas, lançamentos e fechamentos**, que são os dados que o
sistema não consegue recalcular.

Não persisto:

- **A auditoria.** Fica em memória (`RegistroAuditoriaEmMemoria`) e some ao
  fechar o programa. Ela existe para mostrar os eventos funcionando nesta
  entrega. Se fosse para valer, seria uma tabela no SQLite ou um arquivo de
  log, e bastaria trocar o adaptador na raiz de composição.
- **Os eventos.** São publicados e entregues na hora; não guardo um histórico
  deles. Isso tem uma consequência, que explico na pergunta sobre atomicidade.
- **O extrato, a conciliação e os totais do fechamento.** São derivados: dá
  para recalcular a partir dos lançamentos a qualquer momento. Guardar seria
  ter duas fontes da mesma verdade.
- **A categoria como tabela própria.** Gravo só o nome dentro do lançamento.
  A `Categoria` não tem identidade (duas categorias com o mesmo nome são
  iguais), então não precisa de `id`.
- **As simulações de investimento.** São uma conta feita na hora, sem estado
  que precise voltar depois.

### Houve algum teste que passava em memória e falhou no SQLite?

Aconteceu o contrário. Na primeira execução da suíte de contrato, **5 testes
falharam na memória e passaram no SQLite**:

- `test_alterar_sem_atualizar_nao_muda_o_que_esta_guardado`
- `test_recategorizar_sem_atualizar_nao_muda_o_guardado`
- `test_reabrir_sem_atualizar_nao_muda_o_guardado`
- `test_lancamentos_do_fechamento_refletem_o_que_esta_salvo`
- `test_erro_no_meio_desfaz_tudo` (da unidade de trabalho)

A primeira versão do repositório em memória guardava o próprio objeto no
dicionário, como no capítulo 16. Então quem fazia `obter` recebia o mesmo
objeto que estava "gravado", e qualquer `debitar` já mudava o que estava
guardado, mesmo sem chamar `atualizar`. No SQLite isso não acontece, porque o
`obter` monta um objeto novo a partir da linha da tabela. Isso também quebrava
o desfazer da unidade de trabalho: ela restaurava o dicionário, mas os objetos
dentro dele já tinham sido alterados.

O que isso revelou: a memória estava sendo **mais permissiva** que o banco, e
um caso de uso que esquecesse de chamar `atualizar` passaria em todos os testes
em memória e perderia dados no SQLite. A correção foi fazer a memória se
comportar como o banco: ela guarda e devolve **cópias** (`deepcopy`), e o
repositório de fechamentos em memória passou a montar a lista de lançamentos a
partir do repositório de lançamentos, como o SQLite faz com a tabela.

Uma diferença continua, e foi decisão consciente: o SQLite recusa lançamento de
uma conta que não existe (chave estrangeira com `PRAGMA foreign_keys = ON`) e a
memória não verifica isso. Deixei esse caso num teste só do SQLite
(`test_sqlite_recusa_lancamento_de_conta_inexistente`) e não no contrato. Na
prática não aparece, porque todo caso de uso busca a conta antes de lançar.

### Quantas violações de dependência o teste de arquitetura encontrou na primeira vez?

**Uma.** Escrevi os testes de arquitetura antes de reorganizar o código, logo
depois de só mover os arquivos da parte 3 para as pastas das camadas. O teste
acusou:

```
aplicacao/servico_importacao.py importa infraestrutura
```

O `ServicoImportacao` (aplicação) importava `CriadorImportador` e `BancoOrigem`
de `importador.py`, que é infraestrutura (interpreta texto de arquivo). Era a
inversão de dependência pela metade que já existia na parte 3: o serviço
recebia o criador por injeção, mas o **tipo** dele ainda vinha da camada de
fora.

Resolvi movendo o contrato para quem usa: `Importador`, `FabricaImportador`,
`BancoOrigem` e `LinhaExtrato` estão em `aplicacao/portas.py`. A infraestrutura
implementa esses contratos (`ImportadorBancoAlfa`, `ImportadorBancoBeta`,
`CriadorImportador`). Aproveitei para fazer o importador devolver `LinhaExtrato`
(descrição, valor, data, tipo) em vez de `Lancamento`: quem decide a categoria
e a conta é o caso de uso, não quem lê o texto do banco.

### Se eu quisesse trocar o SQLite por um ORM, quais arquivos mudariam?

Mudariam:

- `infraestrutura/repositorios_sqlite.py`, ou melhor, entraria um
  `repositorios_orm.py` ao lado dele, com as mesmas três classes implementando
  os mesmos contratos.
- `infraestrutura/conexao_sqlite.py`, que daria lugar ao mapeamento das tabelas
  e à criação da sessão.
- `infraestrutura/unidade_de_trabalho.py`, com uma versão que faz `commit` e
  `rollback` na sessão do ORM.
- `composicao.py`, com mais uma opção de armazenamento.
- `tests/infraestrutura/conftest.py`, com mais um valor em
  `params=["memoria", "sqlite"]`. A suíte de contrato roda sem mudar uma linha.

Não mudariam: nada em `dominio/`, `aplicacao/` e `entrada/`, e nenhum dos
testes de contrato. O domínio não herdaria de nenhuma classe base do ORM: o
mapeamento ficaria do lado de fora (mapeamento imperativo, no estilo Data
Mapper), e o teste de arquitetura já impede `sqlalchemy` dentro do domínio.

## Respostas da entrega final

### 1. Quais padrões usei e para qual problema?

| Padrão | Onde | A dor antes dele |
|---|---|---|
| **Strategy** | `EstrategiaRendimento` (juros simples e compostos) e `EstrategiaCorrecaoMonetaria` (IPCA e Selic) | Sem ele, a aplicação financeira precisaria de um `if` por tipo de investimento, e cada tipo novo mexeria nela. Com ele, a `AplicacaoFinanceira` recebe a estratégia e não sabe qual é. |
| **Simple Factory** (uma convenção, não um padrão do GoF) | `CriadorImportador`, `CriadorExportador`, `CriadorEstrategiaRendimento` | Sem ela, a escolha "qual importador para qual banco" ficaria repetida em cada lugar que precisasse. Com ela, fica num `if/elif` só. |
| **Template Method** | `ExportadorEmArquivo.exportar()` e as subclasses CSV, HTML e PDF | Os três exportadores repetiam cabeçalho, corpo, rodapé e o salvamento do arquivo. Agora `exportar()` fixa os passos e cada subclasse só implementa `criar_documento()`. Na parte 3 chamei isso de Factory Method; olhando de novo, `criar_documento()` devolve um texto, e não um objeto de uma família, então o nome certo é Template Method. |
| **Injeção de dependências e raiz de composição** | Construtores dos casos de uso e `composicao.py` | Os serviços criavam colaboradores por dentro e não dava para trocar memória por SQLite sem editar código. |
| **Repository** | `dominio/repositorios.py` com versões em memória e SQLite | Sem ele, ou o caso de uso teria SQL dentro, ou os dados sumiriam ao fechar o programa. |
| **Unit of Work** | `UnidadeDeTrabalho` em `aplicacao/portas.py`, versões SQLite e memória | Registrar um lançamento grava duas coisas (o lançamento e o saldo da conta). Sem uma transação, uma falha no meio deixaria o saldo errado. |
| **Ports and Adapters** | Portas em `aplicacao/portas.py`, adaptadores em `infraestrutura/` | É o que permite a regra de dependência: a aplicação define o que precisa e a infraestrutura implementa. |
| **Eventos de domínio com barramento (publicar e assinar)** | `dominio/eventos.py`, `BarramentoEmMemoria`, `aplicacao/manipuladores.py` | Para alertar saldo negativo e registrar auditoria, o `RegistrarLancamento` teria que conhecer o notificador e a auditoria, e cada reação nova seria mais uma linha nele. |
| **Chain of Responsibility** (bônus) | `dominio/categorizacao.py` | Todo lançamento importado caía na mesma categoria genérica, `Importado`. Detalhado na seção do bônus. |

### 2. Quais padrões considerei e recusei?

- **State para o `Fechamento`.** É o candidato mais óbvio, porque o fechamento
  tem estados. Mas hoje são só dois (aberto e fechado), com duas transições, e
  a única diferença de comportamento é aceitar ou não lançamentos. Um `Enum` e
  dois métodos que conferem o estado atual resolvem com menos código. Se
  aparecer um terceiro estado com comportamento próprio (por exemplo,
  "conciliado", que não pode ser reaberto), aí o State passa a se pagar.
- **Composite para categorias.** Seria útil para subcategorias (Alimentação >
  Mercado) com totais somando a árvore. Hoje nenhuma tela ou relatório pede
  subcategoria, então seria estrutura sem uso.
- **Decorator em volta dos casos de uso** (log, tempo de execução). A
  auditoria por eventos já registra o que aconteceu, e medir tempo não é uma
  dor deste projeto.
- **Strategy para a categorização.** Strategy escolhe **um** algoritmo antes de
  rodar. Aqui não sei qual regra vai servir até tentar, e várias regras são
  consultadas em sequência. Por isso fiquei com o Chain of Responsibility.
- **Command com handler.** Os casos de uso já são uma classe por intenção com
  um `executar`. Separar em objeto-comando mais handler só faria sentido com
  uma fila de comandos ou desfazer/refazer.
- **Builder.** Os objetos têm poucos campos e nenhuma montagem em etapas.
- **Singleton para o barramento ou a conexão.** Não é permitido na entrega e
  não é necessário: a raiz de composição cria uma instância e passa a mesma
  para todos.
- **ORM.** Explicado na pergunta 6.

### 3. Quais fatos o sistema anuncia? Os eventos carregam objetos ou identificadores?

| Evento | Quando |
|---|---|
| `ContaAberta` | Uma conta foi criada |
| `LancamentoRegistrado` | Um lançamento foi gravado e o saldo da conta mudou |
| `LancamentoRecategorizado` | A categoria de um lançamento foi corrigida |
| `ExtratoImportado` | Uma importação inteira terminou (publicado depois dos `LancamentoRegistrado` de cada linha) |
| `PeriodoFechado` | Um mês foi fechado |
| `PeriodoReaberto` | Um mês fechado foi reaberto |

Escolhi esses porque são mudanças de estado que já aconteceram e que alguém
além do caso de uso quer saber (a auditoria, os alertas). Os nomes estão no
passado porque são fatos, não ordens. Não anuncio consultas nem simulações,
porque não mudam nada. Também não criei um `SaldoAlterado` separado: o saldo só
muda por causa de um lançamento, então seriam dois eventos para o mesmo fato.

Os eventos carregam **identificadores** (`conta_id`, `lancamento_id`,
`fechamento_id`) e alguns valores simples (tipo, valor, nome da categoria,
saldo), nunca os objetos. São `@dataclass(frozen=True)`, e um teste confere que
todos os campos são `int`, `float` ou `str`. Assim um manipulador não consegue
alterar a conta por engano através do evento, e o evento pode virar uma
mensagem numa fila sem mudar nada.

A exceção que precisei justificar é o `saldo_apos` no `LancamentoRegistrado`.
O alerta de saldo negativo precisa do saldo **daquele momento**. Numa
importação de seis linhas, o saldo fica negativo depois do mercado e volta a
ficar positivo depois do salário. Se o manipulador buscasse a conta no
repositório ao receber o evento, ia ver o saldo do final e nunca avisaria.

### 4. Se uma reação falha, o que acontece? Propago ou isolo?

**Isolo e registro.** Quando o evento é publicado, o lançamento já foi gravado
e confirmado: o fato é verdadeiro. Um alerta que não conseguiu ser enviado não
pode desfazer um lançamento que aconteceu, nem impedir que os outros
manipuladores rodem.

Na raiz de composição o barramento é criado com
`BarramentoEmMemoria(ao_falhar=RegistrarFalhaDeManipulador(auditoria))`. Se um
manipulador lança exceção, o barramento chama esse `ao_falhar` e passa para o
próximo. A falha aparece na auditoria como `FalhaDeManipulador`, com o nome do
evento, o nome do manipulador e o erro, e dá para ver pela opção 11 do menu.

O teste `test_reacao_que_falha_nao_desfaz_o_lancamento_e_fica_registrada`
mostra isso: o notificador do alerta de saldo negativo está "fora do ar"
(lança `ConnectionError`); o lançamento continua gravado, o alerta de gasto alto
roda normalmente e a auditoria registra a falha. Sem o `ao_falhar`, o
barramento propaga a exceção, e isso também tem teste
(`test_sem_politica_de_falha_o_erro_propaga`), para deixar claro que a política
é uma escolha da montagem, não um acidente.

O limite dessa decisão: o alerta que falhou não é tentado de novo, e como a
auditoria está em memória, o registro da falha se perde quando o programa
fecha.

### 5. O que precisa ser atômico? Está dentro de uma única operação?

- **Registrar um lançamento:** gravar o lançamento e atualizar o saldo da
  conta. Se só um dos dois acontecer, o saldo deixa de bater com os
  lançamentos.
- **Importar um extrato:** todas as linhas e o saldo final, tudo ou nada. Se a
  linha 4 de 6 cai num mês fechado, as linhas 1 a 3 não podem ficar gravadas.
- **Fechar, reabrir e recategorizar:** cada um grava uma alteração, mas também
  passa pela unidade de trabalho, para seguir o mesmo caminho.

Sim, cada caso desses fica dentro de uma única operação: o caso de uso abre uma
`UnidadeDeTrabalho` (`with self._unidade_de_trabalho:`), faz tudo e chama
`confirmar()` no final. Se sair do bloco sem confirmar (por erro ou não), ela
desfaz. No SQLite é `commit` e `rollback` na mesma conexão; na memória, ela
tira uma foto do estado dos repositórios na entrada e restaura se não for
confirmada. Os testes `test_lancamento_e_saldo_sao_atomicos` e
`test_uma_linha_em_periodo_fechado_desfaz_a_importacao_inteira` simulam a falha
no meio.

Por isso o `ImportarExtrato` não chama o `RegistrarLancamento` linha por linha:
cada chamada confirmaria a própria transação, e a importação deixaria de ser
tudo ou nada.

Cada caso de uso é atômico, mas o cenário fixo inteiro não é, e nem deveria
ser: são várias operações, e cada uma que terminou é um fato gravado. Percebi
isso ao interromper o cenário no meio da primeira execução. O aluguel já
estava gravado, o fechamento de agosto não. Na execução seguinte, a primeira
versão do cenário supunha que agosto estava fechado, anunciava "tentando lançar
num período fechado" e o lançamento era aceito. Corrigi o cenário para
consultar o status real do período antes de decidir o que demonstrar
(`test_execucao_anterior_interrompida_e_tratada_sem_lancar_no_periodo_aberto`).

O que **não** está na mesma operação é a publicação dos eventos: ela acontece
depois do `commit`. Se o programa cair entre gravar e publicar, o lançamento
fica gravado e o evento se perde. Para resolver isso de verdade seria preciso
gravar o evento numa tabela na mesma transação e publicar depois (o padrão
Outbox). Deixei anotado como dívida.

### 6. O que não está persistido? O que precisaria ser e quando valeria um ORM?

O que não está persistido está na resposta do módulo 5: auditoria, eventos,
dados derivados (extrato, conciliação, totais), categoria como tabela e
simulações.

O que precisaria ser persistido num sistema de verdade: a **auditoria** (é o
registro de quem fez o quê, não pode sumir ao fechar o programa) e os
**eventos ainda não entregues** (o Outbox da pergunta 5).

Um ORM valeria a pena quando o SQL escrito à mão começar a se repetir e a
mudar com frequência. Por exemplo: categorias com subcategorias, metas por
categoria, várias contas por usuário, e principalmente quando o esquema
precisar evoluir com dados já gravados, o que pede migrações (que um ORM como o
SQLAlchemy resolve junto com o Alembic). Hoje são três tabelas e as consultas
cabem em poucas linhas, então escrever o SQL foi mais simples e me fez
entender o que o ORM faria por baixo.

### 7. Qual interface escolhi e por quê? O que mudaria se trocasse?

Escolhi **cenário fixo e menu de terminal**, os dois no mesmo `main.py`
(`--modo cenario` ou `--modo menu`).

- O **cenário** é a demonstração: roda sem digitar nada, passa por todos os
  casos de uso importantes e, rodado duas vezes, mostra a persistência.
- O **menu** mostra que a interface só chama casos de uso e que os erros são
  traduzidos para a linguagem de quem está no terminal: uma
  `ContaNaoEncontradaError` vira `Nao foi possivel: Conta 7 nao encontrada`,
  um valor digitado errado vira `Nao foi possivel: 'muito' nao e um numero`,
  e o menu continua aberto.
- Os dois rodam só com Python, sem instalar nada além do `pytest`. Uma API REST
  exigiria FastAPI e Uvicorn e não mostraria nenhum conceito a mais.

Se eu trocasse por REST: entraria um `entrada/api.py` com as rotas, cada rota
chamando o mesmo caso de uso que o menu chama, e a tradução de erros viraria
código HTTP (`ContaNaoEncontradaError` vira 404, `PeriodoFechadoError` vira
409, `ValueError` vira 422). O `main.py` ganharia uma opção para subir o
servidor. Domínio, aplicação e infraestrutura não mudariam, com uma ressalva: o
SQLite do Python não deixa, por padrão, usar a mesma conexão em threads
diferentes, então a raiz de composição precisaria abrir uma conexão por
requisição, ou o `conexao_sqlite.py` precisaria de `check_same_thread=False`.

### 8. Se o sistema usasse mensageria de verdade, quais arquivos mudariam?

Mudariam ou entrariam:

- Um `infraestrutura/barramento_fila.py` novo, implementando a mesma porta
  `BarramentoEventos`: `publicar` transforma o evento em mensagem
  (`asdict(evento)` mais o nome do tipo) e manda para a fila.
- Um consumidor novo (por exemplo `entrada/consumidor.py`), um segundo ponto de
  entrada que lê as mensagens, reconstrói os eventos e chama os mesmos
  manipuladores.
- `composicao.py`, para escolher qual barramento montar.
- A política de falha: o `ao_falhar` daria lugar a novas tentativas e a uma
  fila de mensagens com erro.

Não mudariam: `dominio/` inteiro (os eventos já são dados simples e
serializáveis), os casos de uso (eles só conhecem a porta) e os manipuladores.

Dois cuidados que a fila traria: uma mensagem pode chegar duas vezes, então os
manipuladores precisariam ser idempotentes (a auditoria não pode registrar o
mesmo lançamento duas vezes); e o problema do evento perdido entre gravar e
publicar ficaria mais sério, o que tornaria o Outbox necessário.

### 9. O que eu mudaria se começasse de novo?

- **Dinheiro em `Decimal` (ou em centavos inteiros) desde a parte 1.** A
  auditoria do cenário já mostra um saldo de `3072.0499999999997`. Trocar
  agora mexeria em todas as camadas, por isso ficou como dívida, com o teste
  `xfail` lembrando.
- **Identidade e `conta_id` no lançamento desde o começo.** Boa parte do
  trabalho desta parte foi colocar `id` em classes que nasceram sem.
- **Rever a `Conciliacao`.** Ela compara créditos com débitos de uma lista, o
  que não é bem o que um banco chama de conciliação (comparar o saldo do
  sistema com o saldo do extrato do banco). Ela continua no domínio, testada,
  mas nenhum caso de uso usa.
- **Começar pelos testes de contrato e de arquitetura.** Os dois pegaram
  problemas reais (a memória mais permissiva e o import errado) que eu não teria
  visto só rodando o programa.
- **Auditoria persistida no SQLite**, para a falha de manipulador não sumir.

## Padrão do bônus: Chain of Responsibility

### A dor

Na parte 3, os importadores criavam todo lançamento com
`Categoria("Importado")`:

```python
lancamentos.append(
    Lancamento(
        descricao=descricao,
        valor=abs(valor),
        data=date.fromisoformat(data_str),
        categoria=Categoria("Importado"),
        tipo=tipo,
    )
)
```

Importar um extrato de 30 linhas deixava 30 lançamentos na mesma categoria, e
qualquer relatório por categoria ficava inútil. A saída simples seria um `if`
por palavra dentro do importador, mas teria três problemas: cada banco teria a
sua cópia das regras; os critérios são de tipos diferentes (palavra na
descrição, tipo do lançamento, uma categoria final de segurança) e a ordem
entre eles importa; e uma regra nova significaria editar o mesmo método toda
vez.

### Como ficou

Cada critério é um elo (`RegraCategorizacao`) que decide ou repassa ao próximo:

```python
def categorizar(self, descricao: str, tipo: str) -> Categoria:
    categoria = self._tentar(descricao, tipo)
    if categoria is not None:
        return categoria
    if self._proxima is None:
        raise NenhumaRegraCategorizouError(...)
    return self._proxima.categorizar(descricao, tipo)
```

Os elos concretos são `RegraPorPalavraChave` (ignora maiúsculas e acentos),
`RegraPorTipo` e `RegraPadrao`, que sempre responde. A cadeia é montada na raiz
de composição, em `montar_categorizador()`:

```
Salário -> Alimentação -> Transporte -> Moradia -> Saúde
    -> (qualquer crédito) Outras receitas -> (o resto) Importado
```

Os importadores não conhecem mais categoria nenhuma: devolvem `LinhaExtrato`, e
o `ImportarExtrato` pede a categoria para a cadeia. O `RegistrarLancamento`
usa a mesma cadeia quando a pessoa deixa a categoria em branco. Quando a cadeia
erra (uma livraria cai em "Importado"), o `RecategorizarLancamento` corrige.

### As quatro respostas antes de programar

1. **Qual é a dor?** Lançamentos importados sem categoria útil, todos em
   "Importado".
2. **Qual padrão e qual outro considerei?** Chain of Responsibility. Considerei
   o Strategy e descartei, porque Strategy escolhe um algoritmo antes, e aqui
   várias regras são tentadas em sequência até uma responder. Considerei
   também a alternativa que o capítulo 23 aponta como mais simples em Python,
   uma lista de funções percorrida com `for`. Ela funcionaria. Fiquei com as
   classes porque cada elo tem estado próprio (a categoria e as palavras já
   normalizadas), cada regra pode ser testada sozinha, e a regra final que
   sempre responde virou uma classe explícita em vez de um "se nada der certo"
   escondido no fim do `for`.
3. **O que ficou mais simples e o que ficou mais complicado?** Ficou simples
   acrescentar uma regra (é uma classe nova e uma linha na montagem, há um
   teste que faz exatamente isso) e os importadores ficaram menores. Ficou mais
   complicado saber **qual** regra decidiu: o resultado é só a categoria, e para
   descobrir de onde ela veio é preciso olhar a ordem da cadeia. E a ordem é
   importante: "Salário ACME" é crédito, e se a `RegraPorTipo` viesse antes da
   regra de palavra-chave, viraria "Outras receitas".
4. **Como vou testar e o que o teste prova que antes não dava?** Cada regra
   sozinha; a cadeia parando na primeira resposta (com um elo que anota se foi
   consultado); a ordem importando; a cadeia sem regra final falhando com um
   erro claro; e, no caso de uso, um extrato importado saindo com três
   categorias diferentes, o que antes era impossível
   (`test_importa_categoriza_e_aplica_na_conta`).

### Adaptação ao meu caso

O capítulo 23 sugere para o financeiro uma regra por descrição, uma por valor e
uma final que classifica como "Outros". Troquei a regra por valor por uma
regra por **tipo**: no meu extrato o valor não indica categoria, mas um crédito
que nenhuma palavra reconheceu quase sempre é uma receita. A categoria final
continua se chamando "Importado", como na parte 3, para quem já usava o sistema
ver a mesma coisa quando nada for reconhecido. Também acrescentei a
normalização de acentos, porque os extratos vêm com e sem acento
("Farmácia", "FARMACIA").

### Custo

- Quatro classes (a base e três regras) e uma função de montagem, onde antes
  havia uma linha fixa.
- Indireção: para entender uma categorização é preciso seguir a cadeia elo a
  elo.
- A ordem virou parte da regra de negócio e mora na raiz de composição.
- Uma cadeia mal montada (sem a regra final) só falha em tempo de execução, no
  primeiro lançamento que nenhuma regra reconhece. Há um teste para isso e o
  erro diz o que falta.

### Fontes pesquisadas

- Capítulo 23 do material da disciplina, "Bônus: padrões que ficaram de fora":
  <https://eduardo-da-silva.github.io/poo2/modulo6/capitulo23/>
- Refactoring.Guru, Chain of Responsibility:
  <https://refactoring.guru/pt-br/design-patterns/chain-of-responsibility>
- GAMMA, E.; HELM, R.; JOHNSON, R.; VLISSIDES, J. *Padrões de Projeto:
  soluções reutilizáveis de software orientado a objetos*. Porto Alegre:
  Bookman, 2000.

## Dívidas conhecidas

- **Dinheiro em `float`.** Coluna `REAL` no SQLite e `float` no domínio. O
  certo seria `Decimal` ou centavos inteiros. Fica visível no teste
  `test_valores_monetarios_usam_decimal`, marcado como `xfail(strict=True)`: se
  um dia passar, o `strict` faz a suíte avisar para tirar a marca.
- **Auditoria só em memória.**
- **Eventos publicados depois do `commit`, sem Outbox.**
- **Consultas repetidas na importação.** O `ImportarExtrato` pergunta pelo
  fechamento do mês a cada linha, e reconstituir um fechamento carrega os
  lançamentos dele. Com poucos lançamentos não faz diferença; com muitos, seria
  o problema de N+1 consultas.
- **A memória não confere a chave estrangeira** entre lançamento e conta, ao
  contrário do SQLite (explicado nas respostas do módulo 5).
