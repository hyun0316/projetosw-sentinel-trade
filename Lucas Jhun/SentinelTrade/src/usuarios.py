from abc import ABC, abstractmethod
import hashlib
import hmac


class Usuario(ABC):
    def __init__(self, usuario_id, nome, senha_hash, salt):
        self.id = usuario_id
        self.nome = nome
        self.__senha_hash = senha_hash
        self.__salt = salt

    @property
    @abstractmethod
    def perfil(self):
        pass

    def verificar_senha(self, senha):
        tentativa = hashlib.pbkdf2_hmac(
            "sha256", senha.encode("utf-8"), bytes.fromhex(self.__salt), 200_000
        ).hex()
        return hmac.compare_digest(tentativa, self.__senha_hash)


class Investidor(Usuario):
    @property
    def perfil(self):
        return "INVESTIDOR"


class Administrador(Usuario):
    @property
    def perfil(self):
        return "ADMIN"


class AnalistaRisco(Usuario):
    @property
    def perfil(self):
        return "ANALISTA"


def criar_objeto_usuario(linha):
    classes = {
        "INVESTIDOR": Investidor,
        "ADMIN": Administrador,
        "ANALISTA": AnalistaRisco,
    }
    classe = classes[linha["perfil"]]
    return classe(linha["id"], linha["nome"], linha["senha_hash"], linha["salt"])
