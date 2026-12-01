import json
from urllib.error import URLError
from urllib.request import urlopen


def main():
    try:
        with urlopen("http://127.0.0.1:8765/cotacoes", timeout=3) as resposta:
            dados = json.load(resposta)
        print("=== Cotacoes - SentinelTrade ===")
        for ativo in dados["cotacoes"]:
            print(f"{ativo['simbolo']} - {ativo['preco']} ({ativo['variacao']}) - "
                  f"{ativo['atualizado_em']} UTC")
    except (URLError, TimeoutError, ValueError, KeyError):
        print("Nao foi possivel consultar o BFF.")


if __name__ == "__main__":
    main()
