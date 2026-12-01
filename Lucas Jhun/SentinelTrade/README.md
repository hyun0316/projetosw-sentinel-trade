# SentinelTrade

Disciplina: Projeto de Software  
Aluno: Lucas Jhun  
RA: 10395572

## Sobre o projeto

O SentinelTrade é um projeto de sistema para simular a compra e venda de ativos financeiros.

A ideia é que um investidor consiga acessar sua conta, consultar o saldo e a carteira, ver cotações, enviar ordens de compra ou venda e acompanhar o andamento dessas ordens. O sistema também deve verificar se o usuário tem saldo ou ativos suficientes antes de aceitar uma operação.

O projeto utiliza apenas dados e operações simuladas, sem dinheiro real. Os nomes das empresas são reais, mas os preços e as variações são fictícios.

## Tecnologias

- Python 3 e SQLite
- Terminal como interface
- BFF HTTP local para consulta de cotacoes
- unittest para testes
- Draw.io para diagramas UML
- Git e GitHub para controle de versoes

Nao e necessario instalar bibliotecas externas.

## Como executar

No terminal, dentro da pasta `SentinelTrade`:

```bash
python3 main.py
```

Selecione `1` para cadastrar um investidor e `2` para entrar com login, senha e codigo MFA simulado. O programa inicializa o banco SQLite e os ativos com cotacoes simuladas automaticamente.

Para criar um administrador ou analista local:

```bash
python3 criar_perfil.py
```

Para demonstrar o BFF, execute em dois terminais:

```bash
python3 bff_servidor.py
```

```bash
python3 cliente_bff.py
```

Para executar os testes:

```bash
python3 -m unittest discover -s tests -v
```

## Organizacao

- `src/`: classes, servicos, repositorios e BFF.
- `database/`: criacao das tabelas e dados ficticios.
- `tests/`: testes automatizados.
- `docs/requisitos/`: requisitos, regras de negocio e rastreabilidade.
- `docs/uml/` e `diagrams/`: diagramas do projeto.
- `docs/bff.md`: explicacao do BFF.
- `docs/evidencias/`: evidencias da execucao e dos testes.

O banco `sentineltrade.db` e criado localmente e nao deve ser enviado ao GitHub.
O BFF atende somente em `127.0.0.1` e demonstra a consulta de cotacoes; login e ordens continuam no programa do terminal.
