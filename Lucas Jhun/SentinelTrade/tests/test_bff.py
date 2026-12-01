import json
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from bff_servidor import RotasBFF
from src.bff import BFF
from src.database import inicializar
from src.repositorio_ordens import RepositorioOrdens


class TesteBFF(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.banco = Path(self.pasta.name) / "teste.db"
        inicializar(self.banco)
        self.bff = BFF(RepositorioOrdens(self.banco))

    def tearDown(self):
        self.pasta.cleanup()

    def test_cotacoes_formatadas(self):
        ativos = self.bff.consultar_cotacoes()
        apple = next(a for a in ativos if a["simbolo"] == "APPLE")
        self.assertEqual(apple["preco"], "R$ 100.00")
        self.assertEqual(apple["variacao"], "0.80%")

    def test_nao_exibe_ativo_inativo(self):
        repositorio = RepositorioOrdens(self.banco)
        conexao = repositorio.abrir()
        try:
            with conexao:
                conexao.execute("UPDATE ativos SET disponivel = 0 WHERE simbolo = ?", ("APPLE",))
        finally:
            conexao.close()
        ativos = self.bff.consultar_cotacoes()
        self.assertNotIn("APPLE", [a["simbolo"] for a in ativos])

    def test_http_cotacoes_e_rota_invalida(self):
        class RotasDeTeste(RotasBFF):
            bff = self.bff

            def log_message(self, formato, *args):
                pass

        servidor = HTTPServer(("127.0.0.1", 0), RotasDeTeste)
        thread = threading.Thread(target=servidor.serve_forever)
        thread.start()
        try:
            endereco = f"http://127.0.0.1:{servidor.server_port}"
            with urlopen(endereco + "/cotacoes") as resposta:
                self.assertEqual(resposta.status, 200)
                dados = json.load(resposta)
                self.assertEqual(len(dados["cotacoes"]), 5)
            with self.assertRaises(HTTPError) as erro:
                urlopen(endereco + "/desconhecida")
            self.assertEqual(erro.exception.code, 404)
        finally:
            servidor.shutdown()
            thread.join()
            servidor.server_close()


if __name__ == "__main__":
    unittest.main()
