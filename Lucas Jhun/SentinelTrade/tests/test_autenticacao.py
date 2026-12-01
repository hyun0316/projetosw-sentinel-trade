import tempfile
import unittest
from pathlib import Path

from src.autenticacao import Autenticacao, ErroAutenticacao
from src.database import RepositorioUsuarios, conectar, inicializar
from src.usuarios import Investidor


class TesteAutenticacao(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        caminho = Path(self.pasta.name) / "teste.db"
        inicializar(caminho)
        self.repositorio = RepositorioUsuarios(caminho)
        self.auth = Autenticacao(self.repositorio)
        self.auth.cadastrar_investidor("aluno", "SenhaTeste123")
        self.caminho = caminho

    def tearDown(self):
        self.pasta.cleanup()

    def test_login_correto_com_mfa(self):
        codigo = self.auth.iniciar_login("aluno", "SenhaTeste123")
        usuario = self.auth.confirmar_mfa(codigo)
        self.assertIsInstance(usuario, Investidor)
        self.assertEqual(usuario.nome, "aluno")

    def test_senha_errada(self):
        with self.assertRaises(ErroAutenticacao):
            self.auth.iniciar_login("aluno", "senhaerrada")

    def test_mfa_errado(self):
        self.auth.iniciar_login("aluno", "SenhaTeste123")
        with self.assertRaises(ErroAutenticacao):
            self.auth.confirmar_mfa("codigo_errado")

    def test_mfa_nao_pode_reutilizar(self):
        codigo = self.auth.iniciar_login("aluno", "SenhaTeste123")
        self.auth.confirmar_mfa(codigo)
        with self.assertRaises(ErroAutenticacao):
            self.auth.confirmar_mfa(codigo)

    def test_nao_salva_senha_original(self):
        conexao = conectar(self.caminho)
        try:
            linha = conexao.execute(
                "SELECT senha_hash, salt FROM usuarios WHERE nome = ?", ("aluno",)
            ).fetchone()
        finally:
            conexao.close()
        self.assertNotEqual(linha["senha_hash"], "SenhaTeste123")
        self.assertEqual(len(linha["salt"]), 32)

    def test_usuario_repetido(self):
        with self.assertRaises(ErroAutenticacao):
            self.auth.cadastrar_investidor("aluno", "OutraSenha123")

    def test_dados_de_carteira_iniciais(self):
        conexao = conectar(self.caminho)
        try:
            conta = conexao.execute("SELECT saldo FROM contas").fetchone()
            limite = conexao.execute("SELECT valor_maximo FROM limites").fetchone()
        finally:
            conexao.close()
        self.assertEqual(conta["saldo"], "10000.00")
        self.assertEqual(limite["valor_maximo"], "5000.00")


if __name__ == "__main__":
    unittest.main()
