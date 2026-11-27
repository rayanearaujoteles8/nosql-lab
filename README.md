# Aprenda+ | Atividade 02 – G2

Catálogo de cursos em MongoDB com PyMongo, carga inicial, validação e menu de terminal.

## Como executar

Use Python 3.10+ e um banco MongoDB Atlas ou um MongoDB local em replica set. O usuário do banco precisa de permissões para criar coleções, índices, ajustar a validação e escrever dados. No Atlas, autorize o IP da sua máquina e use a URI do cluster.

No PowerShell, a partir da pasta nosql-lab:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:MONGO_URI = '<sua URI do MongoDB>'
$env:MONGO_DB = 'aprendamais'
.\.venv\Scripts\python.exe -m mongo_cursos.seed
.\.venv\Scripts\python.exe -m mongo_cursos.main
```

No Linux ou macOS, use `python3 -m venv .venv`, `.venv/bin/python` e `export` para definir as variáveis. Passe sua URI somente no ambiente de execução. As três coleções de negócio são criadas na primeira execução da carga.

O seed demonstra a rejeição de preço negativo pelo MongoDB, com o código 121, e insere 30 cursos de cinco categorias, 10 alunos e 30 matrículas. Execute novamente para conferir a mensagem de carga já executada. A coleção técnica `_cargas` guarda o marcador da carga na mesma transação dos dados, para que uma interrupção não deixe uma carga parcial. A quantidade inicial de vagas disponível em cada curso já desconta sua matrícula de exemplo.

No menu, use 1, 8 e 9 para obter os identificadores de cursos, alunos e matrículas. Matricule um aluno em outro curso com vagas, atualize o progresso para 100 e registre uma nota. O índice único de aluno e curso impede duplicatas. A reserva de vaga e a criação de matrícula são feitas na mesma transação. A remoção de aluno desvincula suas matrículas e devolve suas vagas, também em uma transação.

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

