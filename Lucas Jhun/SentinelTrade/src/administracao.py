from decimal import Decimal, InvalidOperation
import sqlite3


class ErroAdministracao(Exception):
    pass


class ServicoAdministracao:
    def __init__(self, repositorio):
        self.repositorio = repositorio

    def exigir_perfil(self, usuario, perfis):
        if usuario.perfil not in perfis:
            raise ErroAdministracao("Acesso nao autorizado.")

    def validar_valor(self, valor, permitir_negativo=False):
        try:
            numero = Decimal(str(valor).strip())
        except (InvalidOperation, ValueError):
            raise ErroAdministracao("Valor invalido.") from None
        if not numero.is_finite() or (not permitir_negativo and numero <= 0):
            raise ErroAdministracao("Valor invalido.")
        try:
            numero = numero.quantize(Decimal("0.01"))
        except InvalidOperation:
            raise ErroAdministracao("Valor invalido.") from None
        if not permitir_negativo and numero <= 0:
            raise ErroAdministracao("Valor invalido.")
        return str(numero)

    def validar_simbolo(self, simbolo):
        simbolo = simbolo.strip().upper()
        if not (2 <= len(simbolo) <= 10) or not simbolo.isalnum():
            raise ErroAdministracao("Simbolo invalido.")
        return simbolo

    def listar_ativos(self, usuario):
        self.exigir_perfil(usuario, ("ADMIN",))
        return self.repositorio.listar_ativos()

    def cadastrar_ativo(self, usuario, simbolo, preco, variacao):
        self.exigir_perfil(usuario, ("ADMIN",))
        simbolo = self.validar_simbolo(simbolo)
        preco = self.validar_valor(preco)
        variacao = self.validar_valor(variacao, permitir_negativo=True)
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            if self.repositorio.ativo(conexao, simbolo):
                raise ErroAdministracao("Ativo ja cadastrado.")
            conexao.execute(
                "INSERT INTO ativos (simbolo, preco, variacao) VALUES (?, ?, ?)",
                (simbolo, preco, variacao),
            )
            self.repositorio.registrar_evento(conexao, usuario.id, "ATIVO_CADASTRADO", simbolo)
            conexao.commit()
        except (ErroAdministracao, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def alterar_ativo(self, usuario, simbolo, preco, variacao):
        self.exigir_perfil(usuario, ("ADMIN",))
        simbolo = self.validar_simbolo(simbolo)
        preco = self.validar_valor(preco)
        variacao = self.validar_valor(variacao, permitir_negativo=True)
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            if not self.repositorio.ativo(conexao, simbolo):
                raise ErroAdministracao("Ativo nao encontrado.")
            conexao.execute(
                "UPDATE ativos SET preco = ?, variacao = ?, disponivel = 1, "
                "atualizado_em = CURRENT_TIMESTAMP WHERE simbolo = ?",
                (preco, variacao, simbolo),
            )
            self.repositorio.registrar_evento(conexao, usuario.id, "ATIVO_ALTERADO", simbolo)
            conexao.commit()
        except (ErroAdministracao, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def desativar_ativo(self, usuario, simbolo):
        self.exigir_perfil(usuario, ("ADMIN",))
        simbolo = self.validar_simbolo(simbolo)
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            ativo = self.repositorio.ativo(conexao, simbolo)
            if ativo is None or ativo["disponivel"] == 0:
                raise ErroAdministracao("Ativo nao encontrado ou desativado.")
            conexao.execute("UPDATE ativos SET disponivel = 0 WHERE simbolo = ?", (simbolo,))
            self.repositorio.registrar_evento(conexao, usuario.id, "ATIVO_DESATIVADO", simbolo)
            conexao.commit()
        except (ErroAdministracao, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def listar_limites(self, usuario):
        self.exigir_perfil(usuario, ("ADMIN", "ANALISTA"))
        return self.repositorio.listar_limites()

    def alterar_limite(self, usuario, investidor_id, valor):
        self.exigir_perfil(usuario, ("ADMIN", "ANALISTA"))
        if type(investidor_id) is not int or investidor_id <= 0:
            raise ErroAdministracao("Investidor invalido.")
        valor = self.validar_valor(valor)
        conexao = self.repositorio.abrir()
        try:
            conexao.execute("BEGIN IMMEDIATE")
            if not self.repositorio.investidor(conexao, investidor_id):
                raise ErroAdministracao("Investidor nao encontrado.")
            conexao.execute(
                "UPDATE limites SET valor_maximo = ? WHERE usuario_id = ?",
                (valor, investidor_id),
            )
            detalhes = f"Investidor {investidor_id}: R$ {valor}"
            self.repositorio.registrar_evento(conexao, usuario.id, "LIMITE_ALTERADO", detalhes)
            conexao.commit()
        except (ErroAdministracao, sqlite3.Error):
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def listar_auditoria(self, usuario):
        self.exigir_perfil(usuario, ("ADMIN", "ANALISTA"))
        return self.repositorio.listar_auditoria()
