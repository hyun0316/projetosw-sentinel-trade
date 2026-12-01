from decimal import Decimal
import sqlite3


class ErroOrdem(Exception):
    pass


class ServicoOrdens:
    def __init__(self, repositorio):
        self.repositorio = repositorio

    def enviar(self, usuario, tipo, simbolo, quantidade, chave):
        if usuario.perfil != "INVESTIDOR":
            raise ErroOrdem("Acesso permitido somente ao investidor.")

        tipo = tipo.strip().upper()
        simbolo = simbolo.strip().upper()
        chave = chave.strip()
        if tipo not in ("COMPRA", "VENDA"):
            raise ErroOrdem("Tipo de ordem invalido.")
        if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade <= 0:
            raise ErroOrdem("Quantidade deve ser um inteiro positivo.")
        if not chave or len(chave) > 40:
            raise ErroOrdem("Informe uma chave de ordem de ate 40 caracteres.")

        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            if self.repositorio.chave_existe(conexao, usuario.id, chave):
                raise ErroOrdem("Ordem duplicada.")

            ativo = self.repositorio.ativo(conexao, simbolo)
            if ativo is None or ativo["disponivel"] != 1:
                raise ErroOrdem("Ativo indisponivel.")

            preco = Decimal(ativo["preco"])
            if not preco.is_finite() or preco <= 0:
                raise ErroOrdem("Preco invalido.")
            valor = preco * quantidade
            saldo = self.repositorio.saldo(conexao, usuario.id)
            limite = self.repositorio.limite(conexao, usuario.id)
            if saldo is None or limite is None:
                raise ErroOrdem("Conta ou limite nao encontrado.")

            motivo = ""
            if valor > Decimal(limite["valor_maximo"]):
                motivo = "Limite de risco excedido."
            elif tipo == "COMPRA":
                pendentes = self.repositorio.pendentes(conexao, usuario.id, "COMPRA")
                reservado = sum((Decimal(p["preco"]) * p["quantidade"] for p in pendentes), Decimal("0"))
                if valor > Decimal(saldo["saldo"]) - reservado:
                    motivo = "Saldo insuficiente."
            else:
                posicao = self.repositorio.posicao(conexao, usuario.id, simbolo)
                disponivel = posicao["quantidade"] if posicao else 0
                pendentes = self.repositorio.pendentes(conexao, usuario.id, "VENDA", simbolo)
                disponivel -= sum(p["quantidade"] for p in pendentes)
                if quantidade > disponivel:
                    motivo = "Quantidade de ativos insuficiente."

            status = "REJEITADA" if motivo else "PENDENTE"
            ordem_id = self.repositorio.criar(
                conexao, usuario.id, simbolo, tipo, quantidade, str(preco), status, chave, motivo
            )
            self.repositorio.auditar(conexao, usuario.id, ordem_id, "CRIADA")
            evento = "REJEITADA" if motivo else "VALIDADA"
            self.repositorio.auditar(conexao, usuario.id, ordem_id, evento)
            if motivo:
                self.repositorio.notificar(conexao, usuario.id, f"Ordem {ordem_id} rejeitada: {motivo}")
            conexao.commit()
            return ordem_id, status, motivo
        except (ErroOrdem, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def cancelar(self, usuario, ordem_id):
        if usuario.perfil != "INVESTIDOR":
            raise ErroOrdem("Acesso permitido somente ao investidor.")
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            ordem = self.repositorio.buscar(conexao, usuario.id, ordem_id)
            if ordem is None:
                raise ErroOrdem("Ordem nao encontrada.")
            if ordem["status"] != "PENDENTE":
                raise ErroOrdem("Somente ordens pendentes podem ser canceladas.")

            self.repositorio.mudar_status(conexao, ordem_id, "CANCELADA")
            self.repositorio.auditar(conexao, usuario.id, ordem_id, "CANCELADA")
            self.repositorio.notificar(conexao, usuario.id, f"Ordem {ordem_id} cancelada.")
            conexao.commit()
        except (ErroOrdem, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def executar_simulacao(self, usuario, ordem_id):
        if usuario.perfil != "INVESTIDOR":
            raise ErroOrdem("Acesso permitido somente ao investidor.")
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            ordem = self.repositorio.buscar(conexao, usuario.id, ordem_id)
            if ordem is None:
                raise ErroOrdem("Ordem nao encontrada.")
            if ordem["status"] != "PENDENTE":
                raise ErroOrdem("Esta ordem nao pode ser executada novamente.")

            quantidade = ordem["quantidade"]
            preco = Decimal(ordem["preco"])
            valor = quantidade * preco
            conta = self.repositorio.saldo(conexao, usuario.id)
            posicao = self.repositorio.posicao(conexao, usuario.id, ordem["simbolo"])
            saldo = Decimal(conta["saldo"])

            if ordem["tipo"] == "COMPRA":
                if saldo < valor:
                    raise ErroOrdem("Saldo insuficiente para executar.")
                quantidade_anterior = posicao["quantidade"] if posicao else 0
                preco_anterior = Decimal(posicao["preco_medio"]) if posicao else Decimal("0")
                quantidade_nova = quantidade_anterior + quantidade
                preco_medio = ((preco_anterior * quantidade_anterior + valor) / quantidade_nova).quantize(Decimal("0.01"))
                conexao.execute(
                    "INSERT INTO posicoes (usuario_id, simbolo, quantidade, preco_medio) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(usuario_id, simbolo) DO UPDATE SET quantidade = ?, preco_medio = ?",
                    (usuario.id, ordem["simbolo"], quantidade_nova, str(preco_medio), quantidade_nova, str(preco_medio)),
                )
                novo_saldo = saldo - valor
            else:
                if posicao is None or posicao["quantidade"] < quantidade:
                    raise ErroOrdem("Quantidade insuficiente para executar.")
                conexao.execute(
                    "UPDATE posicoes SET quantidade = ? WHERE usuario_id = ? AND simbolo = ?",
                    (posicao["quantidade"] - quantidade, usuario.id, ordem["simbolo"]),
                )
                novo_saldo = saldo + valor

            conexao.execute(
                "UPDATE contas SET saldo = ? WHERE usuario_id = ?",
                (str(novo_saldo), usuario.id),
            )
            self.repositorio.mudar_status(conexao, ordem_id, "EXECUTADA")
            self.repositorio.auditar(conexao, usuario.id, ordem_id, "EXECUTADA")
            self.repositorio.notificar(conexao, usuario.id, f"Ordem {ordem_id} executada.")
            conexao.commit()
        except (ErroOrdem, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def simular_falha(self, usuario, ordem_id):
        if usuario.perfil != "INVESTIDOR":
            raise ErroOrdem("Acesso permitido somente ao investidor.")
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            ordem = self.repositorio.buscar(conexao, usuario.id, ordem_id)
            if ordem is None:
                raise ErroOrdem("Ordem nao encontrada.")
            if ordem["status"] != "PENDENTE":
                raise ErroOrdem("Somente ordens pendentes podem falhar.")
            self.repositorio.mudar_status(conexao, ordem_id, "FALHA")
            self.repositorio.auditar(conexao, usuario.id, ordem_id, "FALHA")
            self.repositorio.notificar(conexao, usuario.id, f"Ordem {ordem_id}: falha na corretora simulada.")
            conexao.commit()
        except (ErroOrdem, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()
