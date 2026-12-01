-- SentinelTrade - N2
-- Estrutura do banco de dados SQLite
-- Os dados e operacoes sao simulados.

PRAGMA foreign_keys = ON;

-- Usuarios que acessam o sistema: investidor, administrador e analista.
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    perfil TEXT NOT NULL CHECK (perfil IN ('INVESTIDOR', 'ADMIN', 'ANALISTA'))
);

-- Saldo disponivel para as operacoes simuladas.
CREATE TABLE IF NOT EXISTS contas (
    usuario_id INTEGER PRIMARY KEY REFERENCES usuarios(id),
    saldo TEXT NOT NULL
);

-- Ativos disponiveis e suas cotacoes simuladas.
CREATE TABLE IF NOT EXISTS ativos (
    simbolo TEXT PRIMARY KEY,
    preco TEXT NOT NULL,
    variacao TEXT NOT NULL DEFAULT '0',
    atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    disponivel INTEGER NOT NULL DEFAULT 1 CHECK (disponivel IN (0, 1))
);

-- Quantidade e preco medio dos ativos de cada investidor.
CREATE TABLE IF NOT EXISTS posicoes (
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    simbolo TEXT NOT NULL REFERENCES ativos(simbolo),
    quantidade INTEGER NOT NULL CHECK (quantidade >= 0),
    preco_medio TEXT NOT NULL,
    PRIMARY KEY (usuario_id, simbolo)
);

-- Limite financeiro permitido por ordem de cada investidor.
CREATE TABLE IF NOT EXISTS limites (
    usuario_id INTEGER PRIMARY KEY REFERENCES usuarios(id),
    valor_maximo TEXT NOT NULL
);

-- Ordens de compra e venda com status e chave contra duplicidade.
CREATE TABLE IF NOT EXISTS ordens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    simbolo TEXT NOT NULL REFERENCES ativos(simbolo),
    tipo TEXT NOT NULL CHECK (tipo IN ('COMPRA', 'VENDA')),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDENTE', 'EXECUTADA', 'CANCELADA', 'REJEITADA', 'FALHA')),
    chave TEXT NOT NULL,
    motivo TEXT NOT NULL DEFAULT '',
    criada_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (usuario_id, chave)
);

-- Historico dos eventos importantes do sistema.
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    ordem_id INTEGER REFERENCES ordens(id),
    evento TEXT NOT NULL,
    detalhes TEXT NOT NULL DEFAULT '',
    data TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Mensagens para os investidores sobre as ordens.
CREATE TABLE IF NOT EXISTS notificacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    mensagem TEXT NOT NULL,
    data TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Evita alterar ou apagar registros de auditoria por engano.
CREATE TRIGGER IF NOT EXISTS bloquear_alteracao_auditoria
BEFORE UPDATE ON auditoria
BEGIN
    SELECT RAISE(ABORT, 'Auditoria nao pode ser alterada');
END;

CREATE TRIGGER IF NOT EXISTS bloquear_exclusao_auditoria
BEFORE DELETE ON auditoria
BEGIN
    SELECT RAISE(ABORT, 'Auditoria nao pode ser excluida');
END;
