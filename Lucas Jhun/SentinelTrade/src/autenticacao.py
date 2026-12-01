import hashlib
import hmac
import secrets
import sqlite3

from .usuarios import criar_objeto_usuario


class ErroAutenticacao(Exception):
    pass


class Autenticacao:
    def __init__(self, repositorio):
        self.repositorio = repositorio
        self._usuario_pendente = None
        self._codigo_pendente = None

    def cadastrar_investidor(self, nome, senha):
        return self._cadastrar(nome, senha, "INVESTIDOR")

    def cadastrar_perfil_local(self, nome, senha, perfil):
        if perfil not in ("ADMIN", "ANALISTA"):
            raise ErroAutenticacao("Perfil invalido.")
        return self._cadastrar(nome, senha, perfil)

    def _cadastrar(self, nome, senha, perfil):
        nome = nome.strip()
        if not (2 <= len(nome) <= 40):
            raise ErroAutenticacao("O usuario deve ter de 2 a 40 caracteres.")
        if len(senha) < 8:
            raise ErroAutenticacao("A senha deve ter pelo menos 8 caracteres.")

        # A senha e salva como hash, nao em texto puro.
        salt = secrets.token_bytes(16)
        senha_hash = hashlib.pbkdf2_hmac(
            "sha256", senha.encode("utf-8"), salt, 200_000
        ).hex()
        try:
            return self.repositorio.criar(nome, senha_hash, salt.hex(), perfil)
        except sqlite3.IntegrityError:
            raise ErroAutenticacao("Usuario ja cadastrado.") from None

    def iniciar_login(self, nome, senha):
        self._usuario_pendente = None
        self._codigo_pendente = None
        linha = self.repositorio.buscar_por_nome(nome.strip())
        if linha is None:
            raise ErroAutenticacao("Usuario ou senha incorretos.")

        usuario = criar_objeto_usuario(linha)
        if not usuario.verificar_senha(senha):
            raise ErroAutenticacao("Usuario ou senha incorretos.")

        self._usuario_pendente = usuario
        self._codigo_pendente = f"{secrets.randbelow(1_000_000):06d}"
        return self._codigo_pendente

    def confirmar_mfa(self, codigo):
        usuario = self._usuario_pendente
        codigo_correto = self._codigo_pendente
        self._usuario_pendente = None
        self._codigo_pendente = None

        if (
            usuario is None
            or codigo_correto is None
            or not hmac.compare_digest(codigo_correto, codigo.strip())
        ):
            raise ErroAutenticacao("Codigo MFA incorreto.")
        return usuario
