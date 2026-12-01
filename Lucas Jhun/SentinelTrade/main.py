from getpass import getpass
from decimal import Decimal
import sqlite3

from src.administracao import ErroAdministracao, ServicoAdministracao
from src.autenticacao import Autenticacao, ErroAutenticacao
from src.database import RepositorioUsuarios, inicializar
from src.ordens import ErroOrdem, ServicoOrdens
from src.repositorio_administracao import RepositorioAdministracao
from src.repositorio_ordens import RepositorioOrdens


def menu_investidor(usuario, servico, repositorio):
    while True:
        print("\n=== Operacoes - SentinelTrade ===")
        print("1 - Consultar cotacoes")
        print("2 - Consultar carteira")
        print("3 - Comprar ativo")
        print("4 - Vender ativo")
        print("5 - Cancelar ordem")
        print("6 - Consultar ordens")
        print("7 - Simular execucao pela corretora")
        print("8 - Consultar notificacoes")
        print("9 - Simular falha da corretora")
        print("0 - Sair da conta")
        opcao = input("Escolha: ").strip()

        try:
            if opcao == "1":
                for ativo in repositorio.cotacoes():
                    print(f"{ativo['simbolo']} - R$ {ativo['preco']} ({ativo['variacao']}%) - "
                          f"{ativo['atualizado_em']} UTC")

            elif opcao == "2":
                conta, posicoes = repositorio.carteira(usuario.id)
                print(f"Saldo: R$ {conta['saldo']}")
                for posicao in posicoes:
                    valor = Decimal(posicao["preco"]) * posicao["quantidade"]
                    print(f"{posicao['simbolo']}: {posicao['quantidade']} unidades - "
                          f"preco medio R$ {posicao['preco_medio']} - valor estimado R$ {valor:.2f}")

            elif opcao in ("3", "4"):
                tipo = "COMPRA" if opcao == "3" else "VENDA"
                simbolo = input("Ativo: ")
                quantidade = int(input("Quantidade: "))
                chave = input("Chave unica da ordem (ex: compra1): ")
                ordem_id, status, motivo = servico.enviar(usuario, tipo, simbolo, quantidade, chave)
                print(f"Ordem {ordem_id}: {status}")
                if motivo:
                    print(motivo)

            elif opcao == "5":
                ordem_id = int(input("Numero da ordem: "))
                servico.cancelar(usuario, ordem_id)
                print("Ordem cancelada.")

            elif opcao == "6":
                for ordem in repositorio.listar_ordens(usuario.id):
                    print(f"{ordem['id']} - {ordem['tipo']} {ordem['quantidade']} {ordem['simbolo']} - {ordem['status']}")

            elif opcao == "7":
                ordem_id = int(input("Numero da ordem: "))
                servico.executar_simulacao(usuario, ordem_id)
                print("Ordem executada.")

            elif opcao == "8":
                for aviso in repositorio.listar_notificacoes(usuario.id):
                    print(f"{aviso['data']} - {aviso['mensagem']}")

            elif opcao == "9":
                ordem_id = int(input("Numero da ordem: "))
                servico.simular_falha(usuario, ordem_id)
                print("Falha registrada.")

            elif opcao == "0":
                break
            else:
                print("Opcao invalida.")

        except ValueError:
            print("Numero invalido.")
        except ErroOrdem as erro:
            print(erro)
        except sqlite3.Error:
            print("Erro ao acessar o banco de dados.")


def menu_administracao(usuario, servico):
    while True:
        print("\n=== Administracao - SentinelTrade ===")
        if usuario.perfil == "ADMIN":
            print("1 - Listar ativos")
            print("2 - Cadastrar ativo")
            print("3 - Alterar ativo")
            print("4 - Desativar ativo")
        print("5 - Listar limites dos investidores")
        print("6 - Alterar limite de risco")
        print("7 - Consultar auditoria")
        print("0 - Sair da conta")
        opcao = input("Escolha: ").strip()

        try:
            if opcao == "0":
                break
            elif opcao == "1" and usuario.perfil == "ADMIN":
                for ativo in servico.listar_ativos(usuario):
                    status = "ATIVO" if ativo["disponivel"] else "INATIVO"
                    print(f"{ativo['simbolo']} - R$ {ativo['preco']} ({ativo['variacao']}%) - {status}")
            elif opcao == "2" and usuario.perfil == "ADMIN":
                simbolo = input("Simbolo: ")
                preco = input("Preco: ")
                variacao = input("Variacao (%): ")
                servico.cadastrar_ativo(usuario, simbolo, preco, variacao)
                print("Ativo cadastrado.")
            elif opcao == "3" and usuario.perfil == "ADMIN":
                simbolo = input("Simbolo: ")
                preco = input("Novo preco: ")
                variacao = input("Nova variacao (%): ")
                servico.alterar_ativo(usuario, simbolo, preco, variacao)
                print("Ativo alterado.")
            elif opcao == "4" and usuario.perfil == "ADMIN":
                servico.desativar_ativo(usuario, input("Simbolo: "))
                print("Ativo desativado.")
            elif opcao == "5":
                for investidor in servico.listar_limites(usuario):
                    print(f"{investidor['id']} - {investidor['nome']} - R$ {investidor['valor_maximo']}")
            elif opcao == "6":
                investidor_id = int(input("ID do investidor: "))
                valor = input("Novo limite (R$): ")
                servico.alterar_limite(usuario, investidor_id, valor)
                print("Limite alterado.")
            elif opcao == "7":
                for evento in servico.listar_auditoria(usuario):
                    print(f"{evento['data']} - Usuario {evento['usuario_id']} - {evento['evento']} - {evento['detalhes']}")
            else:
                print("Opcao invalida.")

        except ValueError:
            print("Numero invalido.")
        except ErroAdministracao as erro:
            print(erro)
        except sqlite3.Error:
            print("Erro ao acessar o banco de dados.")


def main():
    try:
        inicializar()
    except (OSError, sqlite3.Error):
        print("Erro ao iniciar o banco de dados.")
        return

    autenticacao = Autenticacao(RepositorioUsuarios())
    repositorio = RepositorioOrdens()
    servico = ServicoOrdens(repositorio)
    administracao = ServicoAdministracao(RepositorioAdministracao())

    while True:
        print("\n=== SentinelTrade ===")
        print("1 - Cadastrar investidor")
        print("2 - Fazer login")
        print("0 - Sair")
        opcao = input("Escolha: ").strip()

        try:
            if opcao == "1":
                nome = input("Usuario: ")
                senha = getpass("Senha: ")
                autenticacao.cadastrar_investidor(nome, senha)
                print("Investidor cadastrado.")

            elif opcao == "2":
                nome = input("Usuario: ")
                senha = getpass("Senha: ")
                codigo_teste = autenticacao.iniciar_login(nome, senha)
                print("Codigo MFA simulado:", codigo_teste)
                codigo = input("Codigo MFA: ")
                usuario = autenticacao.confirmar_mfa(codigo)
                print(f"Login realizado: {usuario.nome} ({usuario.perfil})")
                if usuario.perfil == "INVESTIDOR":
                    menu_investidor(usuario, servico, repositorio)
                elif usuario.perfil in ("ADMIN", "ANALISTA"):
                    menu_administracao(usuario, administracao)

            elif opcao == "0":
                break
            else:
                print("Opcao invalida.")

        except ErroAutenticacao as erro:
            print(erro)
        except sqlite3.Error:
            print("Erro ao acessar o banco de dados.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado.")
