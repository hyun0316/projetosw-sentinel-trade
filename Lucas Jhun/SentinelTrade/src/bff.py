class BFF:
    def __init__(self, repositorio):
        self.repositorio = repositorio

    def consultar_cotacoes(self):
        cotacoes = []
        for ativo in self.repositorio.cotacoes():
            cotacoes.append({
                "simbolo": ativo["simbolo"],
                "preco": f"R$ {ativo['preco']}",
                "variacao": f"{ativo['variacao']}%",
                "atualizado_em": ativo["atualizado_em"],
            })
        return cotacoes
