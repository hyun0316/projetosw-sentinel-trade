from .database import ARQUIVO_BANCO, conectar


class RepositorioAdministracao:
    def __init__(self, caminho=ARQUIVO_BANCO):
        self.caminho = caminho

    def abrir(self):
        return conectar(self.caminho)

    def listar_ativos(self):
        conexao = self.abrir()
        try:
            return conexao.execute(
                "SELECT simbolo, preco, variacao, disponivel FROM ativos ORDER BY simbolo"
            ).fetchall()
        finally:
            conexao.close()

    def listar_limites(self):
        conexao = self.abrir()
        try:
            return conexao.execute(
                "SELECT u.id, u.nome, l.valor_maximo FROM usuarios u "
                "JOIN limites l ON u.id = l.usuario_id "
                "WHERE u.perfil = 'INVESTIDOR' ORDER BY u.id"
            ).fetchall()
        finally:
            conexao.close()

    def listar_auditoria(self):
        conexao = self.abrir()
        try:
            return conexao.execute(
                "SELECT usuario_id, ordem_id, evento, detalhes, data "
                "FROM auditoria ORDER BY id DESC LIMIT 20"
            ).fetchall()
        finally:
            conexao.close()

    def ativo(self, conexao, simbolo):
        return conexao.execute(
            "SELECT disponivel FROM ativos WHERE simbolo = ?", (simbolo,)
        ).fetchone()

    def investidor(self, conexao, usuario_id):
        return conexao.execute(
            "SELECT id FROM usuarios WHERE id = ? AND perfil = 'INVESTIDOR'",
            (usuario_id,),
        ).fetchone()

    def registrar_evento(self, conexao, usuario_id, evento, detalhes):
        conexao.execute(
            "INSERT INTO auditoria (usuario_id, evento, detalhes) VALUES (?, ?, ?)",
            (usuario_id, evento, detalhes),
        )
