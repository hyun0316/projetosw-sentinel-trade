from pathlib import Path
import sqlite3

PASTA_PROJETO = Path(__file__).resolve().parent.parent
ARQUIVO_BANCO = PASTA_PROJETO / "sentineltrade.db"


def conectar(caminho=ARQUIVO_BANCO):
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def inicializar(caminho=ARQUIVO_BANCO):
    conexao = conectar(caminho)
    try:
        pasta_sql = PASTA_PROJETO / "database"
        conexao.executescript((pasta_sql / "schema.sql").read_text(encoding="utf-8"))
        conexao.executescript((pasta_sql / "seed.sql").read_text(encoding="utf-8"))
        conexao.commit()
    finally:
        conexao.close()


class RepositorioUsuarios:
    def __init__(self, caminho=ARQUIVO_BANCO):
        self.caminho = caminho

    def criar(self, nome, senha_hash, salt, perfil="INVESTIDOR"):
        conexao = conectar(self.caminho)
        try:
            with conexao:
                cursor = conexao.execute(
                    "INSERT INTO usuarios (nome, senha_hash, salt, perfil) VALUES (?, ?, ?, ?)",
                    (nome, senha_hash, salt, perfil),
                )
                usuario_id = cursor.lastrowid
                if perfil == "INVESTIDOR":
                    # Valores simulados para as operacoes.
                    conexao.execute(
                        "INSERT INTO contas (usuario_id, saldo) VALUES (?, ?)",
                        (usuario_id, "10000.00"),
                    )
                    conexao.execute(
                        "INSERT INTO limites (usuario_id, valor_maximo) VALUES (?, ?)",
                        (usuario_id, "5000.00"),
                    )
                return usuario_id
        finally:
            conexao.close()

    def buscar_por_nome(self, nome):
        conexao = conectar(self.caminho)
        try:
            return conexao.execute(
                "SELECT id, nome, senha_hash, salt, perfil FROM usuarios WHERE nome = ?",
                (nome,),
            ).fetchone()
        finally:
            conexao.close()
