import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from src.bff import BFF
from src.database import RepositorioUsuarios, conectar, inicializar
from src.ordens import ErroOrdem, ServicoOrdens
from src.repositorio_ordens import RepositorioOrdens
from src.usuarios import Investidor


class TesteRevisao(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.banco = Path(self.pasta.name) / "teste.db"
        inicializar(self.banco)
        usuario_id = RepositorioUsuarios(self.banco).criar("teste", "hash", "salt")
        self.usuario = Investidor(usuario_id, "teste", "hash", "salt")
        self.repo = RepositorioOrdens(self.banco)
        self.servico = ServicoOrdens(self.repo)

    def tearDown(self):
        self.pasta.cleanup()

    def test_carteira_valor_estimado(self):
        ordem_id, _, _ = self.servico.enviar(self.usuario, "COMPRA", "APPLE", 2, "a")
        self.servico.executar_simulacao(self.usuario, ordem_id)
        _, posicoes = self.repo.carteira(self.usuario.id)
        valor = Decimal(posicoes[0]["preco"]) * posicoes[0]["quantidade"]
        self.assertEqual(valor, Decimal("200.00"))

    def test_cotacao_com_horario(self):
        ativo = self.repo.cotacoes()[0]
        self.assertTrue(ativo["atualizado_em"])
        self.assertEqual(BFF(self.repo).consultar_cotacoes()[0]["atualizado_em"], ativo["atualizado_em"])

    def test_falha_mantem_carteira_e_notifica(self):
        ordem_id, _, _ = self.servico.enviar(self.usuario, "COMPRA", "APPLE", 2, "b")
        antes = self.repo.carteira(self.usuario.id)
        self.servico.simular_falha(self.usuario, ordem_id)
        depois = self.repo.carteira(self.usuario.id)
        self.assertEqual(antes, depois)
        self.assertEqual(self.repo.listar_ordens(self.usuario.id)[0]["status"], "FALHA")
        self.assertIn("falha", self.repo.listar_notificacoes(self.usuario.id)[0]["mensagem"])
        with self.assertRaises(ErroOrdem):
            self.servico.executar_simulacao(self.usuario, ordem_id)

    def test_notificacoes_separadas_por_investidor(self):
        ordem_id, _, _ = self.servico.enviar(self.usuario, "COMPRA", "APPLE", 1, "c")
        self.servico.cancelar(self.usuario, ordem_id)
        outro_id = RepositorioUsuarios(self.banco).criar("outro", "hash", "salt")
        self.assertEqual(len(self.repo.listar_notificacoes(self.usuario.id)), 1)
        self.assertEqual(len(self.repo.listar_notificacoes(outro_id)), 0)

    def test_auditoria_nao_pode_ser_modificada(self):
        self.servico.enviar(self.usuario, "COMPRA", "APPLE", 1, "d")
        conexao = conectar(self.banco)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                conexao.execute("DELETE FROM auditoria")
            with self.assertRaises(sqlite3.DatabaseError):
                conexao.execute("UPDATE auditoria SET evento = 'FALSO'")
        finally:
            conexao.close()

    def test_rejeicao_gera_auditoria(self):
        ordem_id, status, _ = self.servico.enviar(self.usuario, "COMPRA", "APPLE", 60, "e")
        self.assertEqual(status, "REJEITADA")
        conexao = conectar(self.banco)
        try:
            eventos = [r["evento"] for r in conexao.execute(
                "SELECT evento FROM auditoria WHERE ordem_id = ?", (ordem_id,)
            )]
        finally:
            conexao.close()
        self.assertEqual(eventos, ["CRIADA", "REJEITADA"])


if __name__ == "__main__":
    unittest.main()
