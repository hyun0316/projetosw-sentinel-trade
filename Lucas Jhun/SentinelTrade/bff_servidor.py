import json
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer

from src.bff import BFF
from src.database import inicializar
from src.repositorio_ordens import RepositorioOrdens


class RotasBFF(BaseHTTPRequestHandler):
    bff = BFF(RepositorioOrdens())

    def responder(self, codigo, dados):
        corpo = json.dumps(dados).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path != "/cotacoes":
            self.responder(404, {"erro": "Rota nao encontrada."})
            return
        try:
            self.responder(200, {"cotacoes": self.bff.consultar_cotacoes()})
        except sqlite3.Error:
            self.responder(500, {"erro": "Erro ao consultar cotacoes."})


def main():
    try:
        inicializar()
        servidor = HTTPServer(("127.0.0.1", 8765), RotasBFF)
    except (OSError, sqlite3.Error):
        print("Erro ao iniciar o BFF.")
        return
    print("BFF iniciado em http://127.0.0.1:8765/cotacoes")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
