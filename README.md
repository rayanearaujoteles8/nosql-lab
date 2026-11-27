# Aprenda+ | Atividade 02 - G2

Catálogo de cursos em Python com MongoDB. O projeto inclui carga de exemplo, operações de matrícula e um menu de terminal.

## 1. Preparar o Python

Abra o PowerShell dentro da pasta que contém o README e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

O projeto requer Python 3.10 ou superior e PyMongo. Se a pasta .venv já estiver criada, pule o primeiro comando.

## 2. Conectar ao MongoDB

Escolha **uma** das opções. O banco precisa aceitar transações, usadas para registrar uma matrícula e atualizar as vagas juntas.

### Opção A — MongoDB local no Windows

Baixe o [MongoDB Community Server](https://www.mongodb.com/try/download/community) em **Windows x64 → zip** e extraia o arquivo. Em um PowerShell aberto na pasta extraída que contém a subpasta bin, execute:

```powershell
$dados = Join-Path $env:LOCALAPPDATA 'AprendaMais\mongo-data'
New-Item -ItemType Directory -Path $dados -Force | Out-Null
.\bin\mongod.exe --dbpath $dados --bind_ip localhost --port 27018 --replSet rs0
```

Mantenha essa janela aberta. A porta 27018 permite executar o laboratório ao lado de uma instalação que use a porta padrão. Em **outro PowerShell**, volte à pasta do projeto. Só na primeira configuração do banco local, inicialize o replica set:

```powershell
.\.venv\Scripts\python.exe -c "from pymongo import MongoClient; c = MongoClient('mongodb://localhost:27018/?directConnection=true'); print(c.admin.command('replSetInitiate', {'_id': 'rs0', 'members': [{'_id': 0, 'host': 'localhost:27018'}]}))"
```

Aguarde alguns segundos para o servidor se tornar primário. Neste segundo terminal, defina o endereço do banco:

```powershell
$env:MONGO_URI = 'mongodb://localhost:27018/?replicaSet=rs0'
```

### Opção B — MongoDB Atlas

No [MongoDB Atlas](https://cloud.mongodb.com/), abra o cluster e use **Connect → Drivers** para obter a URI. O cluster precisa ter um usuário de banco com permissão para criar coleções e índices, ajustar a validação e ler e gravar dados. Autorize o IP da máquina em **Network Access**.

A URI do Atlas começa com mongodb+srv://. Preencha os campos indicados pelo Atlas usando as credenciais do **usuário do banco**. Se a senha contiver caracteres reservados, como @ ou #, codifique esses caracteres para uso em URL. No PowerShell, execute esta linha sozinha:

```powershell
$env:MONGO_URI = Read-Host -Prompt 'Cole a URI do MongoDB' -AsSecureString | ForEach-Object { [System.Net.NetworkCredential]::new('', $_).Password }
```

Cole apenas a URI no campo solicitado e pressione Enter. Quando voltar ao prompt do PowerShell, prossiga. Mantenha as credenciais fora do código e do repositório.

## 3. Popular e abrir o menu

No mesmo terminal em que definiu MONGO_URI, rode:

```powershell
$env:MONGO_DB = 'aprendamais'
.\.venv\Scripts\python.exe -m mongo_cursos.seed
.\.venv\Scripts\python.exe -m mongo_cursos.seed
.\.venv\Scripts\python.exe -m mongo_cursos.main
```

Em um banco novo, a primeira carga demonstra a rejeição de um curso com preço negativo (código 121) e insere 30 cursos em cinco categorias, 10 alunos e 30 matrículas. A segunda informa que a carga já foi executada. A coleção técnica _cargas grava o marcador junto com os dados em uma transação para evitar duplicação e cargas parciais.

No menu, escolha **1** e pressione Enter nos três filtros para listar os cursos. Use **8** para obter o ID de um aluno. Na opção **2**, escolha um curso com vagas em que esse aluno ainda não esteja matriculado. Copie o ID da matrícula criada, atualize o progresso para **100** na opção **3** e registre uma nota de **1 a 5** na opção **4**. As opções **5 a 7** abrem os relatórios.

No Linux ou macOS, use python3 para criar o ambiente, .venv/bin/python para executar os módulos e export para configurar as variáveis.

## Modelagem

| Coleção | Estrutura e motivo |
|---|---|
| cursos | Instrutor e módulos ficam no documento do curso para carregar a página com uma leitura. Os módulos são ordenados por ordem e contêm título e aulas. A lista tem tamanho limitado pelo conteúdo do curso. |
| alunos | Nome, e-mail único e data de cadastro ficam num documento por aluno. O cadastro é compartilhado pelas matrículas. |
| matriculas | Cada documento referencia o aluno e o curso com ObjectId. Guarda data, progresso, conclusão e nota, quando avaliada. As referências permitem consultar matrículas por aluno ou curso e atualizar uma matrícula por vez. |

### Quando embutir as matrículas seria um erro?

Quando um curso puder receber muitas matrículas ao longo do tempo. O array cresceria junto com cada matrícula, poderia ultrapassar o limite BSON de 16 MB por documento e faria várias atualizações de progresso disputarem o mesmo documento. Também aumentaria o volume lido ao carregar o catálogo. Uma coleção própria permite indexar as matrículas por aluno e por curso e atualizar cada registro individualmente.

## Relatórios

O enunciado pede três relatórios. O menu inclui vagas disponíveis por curso, progresso médio com contagem de matrículas e conclusões por curso, e média das notas com contagem de avaliações por curso.

## Referência

[Documentação do PyMongo](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/)
