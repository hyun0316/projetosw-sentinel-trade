import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from src.database import RepositorioUsuarios, conectar, inicializar
from src.ordens import ErroOrdem, ServicoOrdens
from src.repositorio_ordens import RepositorioOrdens
from src.usuarios import Investidor


class TesteOrdens(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "teste.db"
        inicializar(self.caminho)
        usuario_id = RepositorioUsuarios(self.caminho).criar("Lucas", "hash", "salt")
        self.usuario = Investidor(usuario_id, "Lucas", "hash", "salt")
        self.repositorio = RepositorioOrdens(self.caminho)
        self.servico = ServicoOrdens(self.repositorio)

    def tearDown(self):
        self.pasta.cleanup()

    def ordem(self, tipo="COMPRA", simbolo="APPLE", quantidade=1, chave="ordem1"):
        return self.servico.enviar(self.usuario, tipo, simbolo, quantidade, chave)

    def status(self, ordem_id):
        conexao = conectar(self.caminho)
        try:
            return conexao.execute("SELECT status FROM ordens WHERE id = ?", (ordem_id,)).fetchone()["status"]
        finally:
            conexao.close()

    def test_cotacoes(self):
        self.assertEqual(
            {a["simbolo"] for a in self.repositorio.cotacoes()},
            {"NVIDIA", "APPLE", "SAMSUNG", "HYUNDAI", "TESLA"},
        )

    def test_compra_pendente_nao_altera_saldo(self):
        ordem_id, status, _ = self.ordem(quantidade=3)
        self.assertEqual(status, "PENDENTE")
        self.assertEqual(self.status(ordem_id), "PENDENTE")
        conta, posicoes = self.repositorio.carteira(self.usuario.id)
        self.assertEqual(conta["saldo"], "10000.00")
        self.assertEqual(len(posicoes), 0)

    def test_execucao_compra(self):
        ordem_id, _, _ = self.ordem(quantidade=3)
        self.servico.executar_simulacao(self.usuario, ordem_id)
        conta, posicoes = self.repositorio.carteira(self.usuario.id)
        self.assertEqual(Decimal(conta["saldo"]), Decimal("9700.00"))
        self.assertEqual(posicoes[0]["quantidade"], 3)
        self.assertEqual(posicoes[0]["preco_medio"], "100.00")
        self.assertEqual(self.status(ordem_id), "EXECUTADA")

    def test_venda_e_saldo(self):
        ordem_id, _, _ = self.ordem(quantidade=3)
        self.servico.executar_simulacao(self.usuario, ordem_id)
        venda_id, status, _ = self.ordem("VENDA", "APPLE", 2, "venda1")
        self.assertEqual(status, "PENDENTE")
        self.servico.executar_simulacao(self.usuario, venda_id)
        conta, posicoes = self.repositorio.carteira(self.usuario.id)
        self.assertEqual(Decimal(conta["saldo"]), Decimal("9900.00"))
        self.assertEqual(posicoes[0]["quantidade"], 1)

    def test_venda_sem_ativo(self):
        ordem_id, status, motivo = self.ordem("VENDA", "APPLE", 2)
        self.assertEqual(status, "REJEITADA")
        self.assertIn("insuficiente", motivo)
        self.assertEqual(self.status(ordem_id), "REJEITADA")

    def test_limite_de_risco(self):
        _, status, motivo = self.ordem(quantidade=60)
        self.assertEqual(status, "REJEITADA")
        self.assertIn("Limite", motivo)

    def test_reserva_saldo_ordens_pendentes(self):
        self.ordem(quantidade=50, chave="a")
        self.ordem(quantidade=50, chave="b")
        _, status, _ = self.ordem(quantidade=1, chave="c")
        self.assertEqual(status, "REJEITADA")

    def test_reserva_posicao_ordens_pendentes(self):
        ordem_id, _, _ = self.ordem(quantidade=3)
        self.servico.executar_simulacao(self.usuario, ordem_id)
        self.ordem("VENDA", "APPLE", 2, "venda1")
        _, status, _ = self.ordem("VENDA", "APPLE", 2, "venda2")
        self.assertEqual(status, "REJEITADA")

    def test_cancelar_pendente(self):
        ordem_id, _, _ = self.ordem(quantidade=3)
        self.servico.cancelar(self.usuario, ordem_id)
        self.assertEqual(self.status(ordem_id), "CANCELADA")
        conta, _ = self.repositorio.carteira(self.usuario.id)
        self.assertEqual(conta["saldo"], "10000.00")

    def test_nao_cancelar_executada(self):
        ordem_id, _, _ = self.ordem()
        self.servico.executar_simulacao(self.usuario, ordem_id)
        with self.assertRaises(ErroOrdem):
            self.servico.cancelar(self.usuario, ordem_id)

    def test_nao_executar_duas_vezes(self):
        ordem_id, _, _ = self.ordem()
        self.servico.executar_simulacao(self.usuario, ordem_id)
        with self.assertRaises(ErroOrdem):
            self.servico.executar_simulacao(self.usuario, ordem_id)
        conta, _ = self.repositorio.carteira(self.usuario.id)
        self.assertEqual(Decimal(conta["saldo"]), Decimal("9900.00"))

    def test_impedir_chave_duplicada(self):
        self.ordem()
        with self.assertRaises(ErroOrdem):
            self.ordem(chave="ordem1")
        self.assertEqual(len(self.repositorio.listar_ordens(self.usuario.id)), 1)

    def test_quantidade_invalida(self):
        with self.assertRaises(ErroOrdem):
            self.ordem(quantidade=0)

    def test_ativo_invalido(self):
        with self.assertRaises(ErroOrdem):
            self.ordem(simbolo="INVALIDO")

    def test_auditoria_e_notificacao(self):
        ordem_id, _, _ = self.ordem()
        self.servico.cancelar(self.usuario, ordem_id)
        conexao = conectar(self.caminho)
        try:
            eventos = [r["evento"] for r in conexao.execute(
                "SELECT evento FROM auditoria WHERE ordem_id = ?", (ordem_id,)
            ).fetchall()]
            notificacoes = conexao.execute(
                "SELECT COUNT(*) FROM notificacoes WHERE usuario_id = ?", (self.usuario.id,)
            ).fetchone()[0]
        finally:
            conexao.close()
        self.assertEqual(eventos, ["CRIADA", "VALIDADA", "CANCELADA"])
        self.assertEqual(notificacoes, 1)

    def test_nao_acessar_ordem_de_outro_investidor(self):
        ordem_id, _, _ = self.ordem()
        outro_id = RepositorioUsuarios(self.caminho).criar("Outro", "hash", "salt")
        outro = Investidor(outro_id, "Outro", "hash", "salt")
        with self.assertRaises(ErroOrdem):
            self.servico.cancelar(outro, ordem_id)
        self.assertEqual(self.status(ordem_id), "PENDENTE")


if __name__ == "__main__":
    unittest.main()
