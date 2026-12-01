from .database import ARQUIVO_BANCO, conectar


class RepositorioOrdens:
    def __init__(self, caminho=ARQUIVO_BANCO):
        self.caminho = caminho

    def abrir(self):
        return conectar(self.caminho)

    def cotacoes(self):
        conexao = self.abrir()
        try:
            return conexao.execute(
                "SELECT simbolo, preco, variacao, atualizado_em FROM ativos "
                "WHERE disponivel = 1 ORDER BY simbolo"
            ).fetchall()
        finally:
            conexao.close()

    def carteira(self, usuario_id):
        conexao = self.abrir()
        try:
            conta = conexao.execute(
                "SELECT saldo FROM contas WHERE usuario_id = ?", (usuario_id,)
            ).fetchone()
            posicoes = conexao.execute(
                "SELECT p.simbolo, p.quantidade, p.preco_medio, a.preco "
                "FROM posicoes p JOIN ativos a ON p.simbolo = a.simbolo "
                "WHERE p.usuario_id = ? AND p.quantidade > 0 ORDER BY p.simbolo",
                (usuario_id,),
            ).fetchall()
            return conta, posicoes
        finally:
            conexao.close()

    def listar_notificacoes(self, usuario_id):
        conexao = self.abrir()
        try:
            return conexao.execute(
                "SELECT mensagem, data FROM notificacoes WHERE usuario_id = ? "
                "ORDER BY id DESC", (usuario_id,)
            ).fetchall()
        finally:
            conexao.close()

    def listar_ordens(self, usuario_id):
        conexao = self.abrir()
        try:
            return conexao.execute(
                "SELECT id, tipo, simbolo, quantidade, preco, status, motivo, chave "
                "FROM ordens WHERE usuario_id = ? ORDER BY id DESC",
                (usuario_id,),
            ).fetchall()
        finally:
            conexao.close()

    def ativo(self, conexao, simbolo):
        return conexao.execute(
            "SELECT preco, disponivel FROM ativos WHERE simbolo = ?", (simbolo,)
        ).fetchone()

    def saldo(self, conexao, usuario_id):
        return conexao.execute(
            "SELECT saldo FROM contas WHERE usuario_id = ?", (usuario_id,)
        ).fetchone()

    def limite(self, conexao, usuario_id):
        return conexao.execute(
            "SELECT valor_maximo FROM limites WHERE usuario_id = ?", (usuario_id,)
        ).fetchone()

    def posicao(self, conexao, usuario_id, simbolo):
        return conexao.execute(
            "SELECT quantidade, preco_medio FROM posicoes WHERE usuario_id = ? AND simbolo = ?",
            (usuario_id, simbolo),
        ).fetchone()

    def pendentes(self, conexao, usuario_id, tipo, simbolo=None):
        sql = "SELECT quantidade, preco FROM ordens WHERE usuario_id = ? AND tipo = ? AND status = 'PENDENTE'"
        dados = [usuario_id, tipo]
        if simbolo is not None:
            sql += " AND simbolo = ?"
            dados.append(simbolo)
        return conexao.execute(sql, dados).fetchall()

    def chave_existe(self, conexao, usuario_id, chave):
        return conexao.execute(
            "SELECT id FROM ordens WHERE usuario_id = ? AND chave = ?",
            (usuario_id, chave),
        ).fetchone() is not None

    def criar(self, conexao, usuario_id, simbolo, tipo, quantidade, preco, status, chave, motivo):
        cursor = conexao.execute(
            "INSERT INTO ordens (usuario_id, simbolo, tipo, quantidade, preco, status, chave, motivo) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (usuario_id, simbolo, tipo, quantidade, preco, status, chave, motivo),
        )
        return cursor.lastrowid

    def buscar(self, conexao, usuario_id, ordem_id):
        return conexao.execute(
            "SELECT * FROM ordens WHERE id = ? AND usuario_id = ?",
            (ordem_id, usuario_id),
        ).fetchone()

    def mudar_status(self, conexao, ordem_id, status):
        conexao.execute("UPDATE ordens SET status = ? WHERE id = ?", (status, ordem_id))

    def auditar(self, conexao, usuario_id, ordem_id, evento):
        conexao.execute(
            "INSERT INTO auditoria (usuario_id, ordem_id, evento) VALUES (?, ?, ?)",
            (usuario_id, ordem_id, evento),
        )

    def notificar(self, conexao, usuario_id, mensagem):
        conexao.execute(
            "INSERT INTO notificacoes (usuario_id, mensagem) VALUES (?, ?)",
            (usuario_id, mensagem),
        )
