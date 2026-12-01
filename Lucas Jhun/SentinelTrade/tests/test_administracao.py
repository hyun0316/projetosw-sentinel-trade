import tempfile
import unittest
from pathlib import Path

from src.administracao import ErroAdministracao, ServicoAdministracao
from src.autenticacao import Autenticacao, ErroAutenticacao
from src.database import RepositorioUsuarios, conectar, inicializar
from src.ordens import ServicoOrdens
from src.repositorio_administracao import RepositorioAdministracao
from src.repositorio_ordens import RepositorioOrdens
from src.usuarios import Administrador, AnalistaRisco, Investidor


class TesteAdministracao(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "teste.db"
        inicializar(self.caminho)
        usuarios = RepositorioUsuarios(self.caminho)
        admin_id = usuarios.criar("admin", "hash", "salt", "ADMIN")
        analista_id = usuarios.criar("analista", "hash", "salt", "ANALISTA")
        investidor_id = usuarios.criar("investidor", "hash", "salt", "INVESTIDOR")
        self.admin = Administrador(admin_id, "admin", "hash", "salt")
        self.analista = AnalistaRisco(analista_id, "analista", "hash", "salt")
        self.investidor = Investidor(investidor_id, "investidor", "hash", "salt")
        self.repositorio = RepositorioAdministracao(self.caminho)
        self.servico = ServicoAdministracao(self.repositorio)

    def tearDown(self):
        self.pasta.cleanup()

    def test_admin_cadastra_ativo(self):
        self.servico.cadastrar_ativo(self.admin, "novo", "35.50", "-1.2")
        ativos = self.servico.listar_ativos(self.admin)
        self.assertIn("NOVO", [a["simbolo"] for a in ativos])

    def test_admin_altera_ativo(self):
        self.servico.alterar_ativo(self.admin, "APPLE", "120", "2.5")
        ativos = self.servico.listar_ativos(self.admin)
        apple = next(a for a in ativos if a["simbolo"] == "APPLE")
        self.assertEqual(apple["preco"], "120.00")
        self.assertEqual(apple["variacao"], "2.50")

    def test_admin_desativa_ativo(self):
        self.servico.desativar_ativo(self.admin, "APPLE")
        cotacoes = RepositorioOrdens(self.caminho).cotacoes()
        self.assertNotIn("APPLE", [a["simbolo"] for a in cotacoes])

    def test_ativo_pode_ser_reativado(self):
        self.servico.desativar_ativo(self.admin, "APPLE")
        self.servico.alterar_ativo(self.admin, "APPLE", "101", "0")
        cotacoes = RepositorioOrdens(self.caminho).cotacoes()
        self.assertIn("APPLE", [a["simbolo"] for a in cotacoes])

    def test_nao_cadastra_ativo_duplicado(self):
        with self.assertRaises(ErroAdministracao):
            self.servico.cadastrar_ativo(self.admin, "APPLE", "30", "1")

    def test_preco_invalido(self):
        for preco in ("0", "-2", "abc", "NaN"):
            with self.subTest(preco=preco):
                with self.assertRaises(ErroAdministracao):
                    self.servico.alterar_ativo(self.admin, "APPLE", preco, "0")

    def test_investidor_nao_pode_administrar(self):
        with self.assertRaises(ErroAdministracao):
            self.servico.cadastrar_ativo(self.investidor, "ZZ", "20", "0")
        with self.assertRaises(ErroAdministracao):
            self.servico.listar_auditoria(self.investidor)
        with self.assertRaises(ErroAdministracao):
            self.servico.alterar_limite(self.investidor, self.investidor.id, "700")

    def test_analista_nao_altera_ativo(self):
        with self.assertRaises(ErroAdministracao):
            self.servico.alterar_ativo(self.analista, "APPLE", "99", "0")

    def test_analista_altera_limite_e_ordem_e_rejeitada(self):
        self.servico.alterar_limite(self.analista, self.investidor.id, "200")
        ordens = ServicoOrdens(RepositorioOrdens(self.caminho))
        _, status, motivo = ordens.enviar(self.investidor, "COMPRA", "APPLE", 3, "chave1")
        self.assertEqual(status, "REJEITADA")
        self.assertIn("Limite", motivo)

    def test_limite_invalido_ou_usuario_invalido(self):
        with self.assertRaises(ErroAdministracao):
            self.servico.alterar_limite(self.admin, self.investidor.id, "-1")
        with self.assertRaises(ErroAdministracao):
            self.servico.alterar_limite(self.admin, self.admin.id, "100")

    def test_auditoria_das_alteracoes(self):
        self.servico.desativar_ativo(self.admin, "HYUNDAI")
        self.servico.alterar_limite(self.analista, self.investidor.id, "700")
        eventos = self.servico.listar_auditoria(self.admin)
        self.assertEqual(eventos[0]["evento"], "LIMITE_ALTERADO")
        self.assertEqual(eventos[1]["evento"], "ATIVO_DESATIVADO")

    def test_cadastro_local_e_login_admin_com_mfa(self):
        autenticacao = Autenticacao(RepositorioUsuarios(self.caminho))
        autenticacao.cadastrar_perfil_local("novo_admin", "SenhaTeste123", "ADMIN")
        codigo = autenticacao.iniciar_login("novo_admin", "SenhaTeste123")
        usuario = autenticacao.confirmar_mfa(codigo)
        self.assertEqual(usuario.perfil, "ADMIN")
        with self.assertRaises(ErroAutenticacao):
            autenticacao.cadastrar_perfil_local("x", "SenhaTeste123", "INVESTIDOR")


if __name__ == "__main__":
    unittest.main()
