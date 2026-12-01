# BFF - SentinelTrade

O **Backend for Frontend (BFF)** e uma camada que prepara os dados do sistema para uma interface especifica.

Nesta implementacao academica, a interface e um cliente em terminal (`cliente_bff.py`) que se comunica por HTTP com o servidor local (`bff_servidor.py`). O servidor usa `BFF` em `src/bff.py` para consultar cotacoes no `RepositorioOrdens`, que acessa o SQLite.

**Fluxo:** Terminal -> HTTP `GET /cotacoes` -> BFF -> RepositorioOrdens -> SQLite -> JSON -> Terminal.

O endpoint `GET /cotacoes` retorna apenas cotacoes publicas simuladas. O login, a carteira, as ordens e a administracao continuam funcionando pelo `main.py` do projeto. Portanto, este BFF e uma demonstracao pequena, nao uma API completa do SentinelTrade.

Nao e necessario HTML nem instalar bibliotecas adicionais. O servidor atende apenas em `127.0.0.1` e nao deve ser publicado na internet.
