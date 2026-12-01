# Matriz de Rastreabilidade do SentinelTrade

Esta matriz relaciona os requisitos da N1 com o código, os testes e os diagramas da N2.

Diagramas:
- `docs/uml/casos-de-uso/casos-de-uso.drawio` — Casos de Uso (N1).
- `diagrams/SentinelTrade_N2_diagram.drawio` — Classes de Análise, Classes de Projeto e Componentes (N2).

| Requisito | Caso de uso associado | Diagrama N2 | Implementação / controle técnico | Teste |
|---|---|---|---|---|
| RF03 - Consultar carteira | Consultar carteira e saldo | Classes de Análise e Componentes | `src/repositorio_ordens.py`: saldo, posições e valor estimado | `test_carteira_valor_estimado` |
| RF04 - Consultar cotações | Consultar cotação | Componentes | `src/repositorio_ordens.py` e `src/bff.py`: preço, variação e horário | `test_cotacao_com_horario`, `test_http_cotacoes_e_rota_invalida` |
| RF05 - Comprar ativos | Enviar ordem de compra | Classes de Projeto e Componentes | `src/ordens.py`: valida saldo e limite antes da compra | `test_execucao_compra` |
| RF06 - Vender ativos | Enviar ordem de venda | Classes de Projeto e Componentes | `src/ordens.py`: verifica a posição disponível | `test_venda_e_saldo`, `test_venda_sem_ativo` |
| RF07 - Cancelar ordens | Cancelar ordem | Classes de Projeto e Componentes | `src/ordens.py`: permite cancelar somente ordem pendente | `test_cancelar_pendente`, `test_nao_cancelar_executada` |
| RF08 - Validar ordens | Validar ordem | Classes de Projeto | `src/ordens.py`: valida dados, saldo, posição e limite | `test_limite_de_risco`, `test_quantidade_invalida` |
| RF10 - Registrar auditoria | Registrar auditoria | Classes de Análise e Componentes | `src/repositorio_ordens.py` e `database/schema.sql`: registro de eventos | `test_rejeicao_gera_auditoria`, `test_auditoria_nao_pode_ser_modificada` |
| RF11 - Enviar notificações | Enviar notificação | Classes de Análise e Componentes | `src/repositorio_ordens.py`: grava e consulta avisos por investidor | `test_notificacoes_separadas_por_investidor` |
| RF12 - Gerenciar ativos | Gerenciar ativos e limites | Classes de Projeto e Componentes | `src/administracao.py`: administração com controle de perfil | `test_admin_altera_ativo`, `test_investidor_nao_pode_administrar` |
| RNF01 - Segurança | Autenticar-se com MFA | Classes de Projeto e Componentes | `src/autenticacao.py`, `src/usuarios.py`: hash de senha, MFA e perfis | `test_login_correto_com_mfa`, `test_nao_salva_senha_original` |
| RNF06 - Confiabilidade | Transmitir ordem à corretora simulada | Classes de Projeto e Componentes | `src/ordens.py`: chave única, controle de status e falha simulada | `test_nao_executar_duas_vezes`, `test_falha_mantem_carteira_e_notifica` |

Os testes estão na pasta `tests/`. As operações são simuladas e utilizam SQLite.
