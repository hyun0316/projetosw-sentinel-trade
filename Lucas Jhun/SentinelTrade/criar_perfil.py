from getpass import getpass
import sqlite3

from src.autenticacao import Autenticacao, ErroAutenticacao
from src.database import RepositorioUsuarios, inicializar


def main():
    inicializar()
    print("=== Cadastro local de perfil ===")
    perfil = input("Perfil (ADMIN/ANALISTA): ").strip().upper()
    nome = input("Usuario: ")
    senha = getpass("Senha: ")
    autenticacao = Autenticacao(RepositorioUsuarios())
    try:
        autenticacao.cadastrar_perfil_local(nome, senha, perfil)
        print("Usuario cadastrado.")
    except ErroAutenticacao as erro:
        print(erro)
    except sqlite3.Error:
        print("Erro ao acessar o banco de dados.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")
