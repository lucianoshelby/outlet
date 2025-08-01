# Dentro do arquivo gerenciamento_usuarios.py
import bcrypt
import psycopg2.extras
from db_manager.db_connector import conectar_bd

def criar_usuario(nome, senha_plana, perfil):
    """
    Cria um novo usuário com uma senha segura (hashed).

    Args:
        nome (str): Nome de login do usuário.
        senha_plana (str): A senha em texto puro.
        perfil (str): O perfil do usuário ('administrador' ou 'vendedor').

    Returns:
        int: O ID do novo usuário, ou None em caso de erro.
    """
    # Passo 1: Gerar o hash da senha
    senha_bytes = senha_plana.encode('utf-8')
    sal = bcrypt.gensalt()
    hash_senha = bcrypt.hashpw(senha_bytes, sal)

    sql = "INSERT INTO Usuarios (nome, senha_hash, perfil) VALUES (%s, %s, %s) RETURNING id;"
    conexao = None
    id_usuario_novo = None
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (nome, hash_senha.decode('utf-8'), perfil))
            id_usuario_novo = cursor.fetchone()[0]
            conexao.commit()
            print(f"Usuário '{nome}' criado com sucesso.")
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao criar usuário: {e}")
    finally:
        if conexao:
            conexao.close()
    return id_usuario_novo

def verificar_senha(nome, senha_plana):
    """
    Verifica se a senha fornecida corresponde ao hash armazenado para um usuário.

    Args:
        nome (str): Nome do usuário.
        senha_plana (str): A senha em texto puro para verificação.

    Returns:
        dict: Os dados do usuário se a senha estiver correta, None caso contrário.
    """
    sql = "SELECT * FROM Usuarios WHERE nome = %s;"
    conexao = None
    usuario = None
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql, (nome,))
            dados_usuario = cursor.fetchone()

            if dados_usuario:
                senha_hash_bd = dados_usuario['senha_hash'].encode('utf-8')
                senha_fornecida_bytes = senha_plana.encode('utf-8')

                # A mágica do bcrypt: ele compara o hash com a senha plana
                if bcrypt.checkpw(senha_fornecida_bytes, senha_hash_bd):
                    print(f"Login bem-sucedido para o usuário '{nome}'.")
                    usuario = dict(dados_usuario)
                else:
                    print(f"Senha incorreta para o usuário '{nome}'.")
    except Exception as e:
        print(f"Erro ao verificar senha: {e}")
    finally:
        if conexao:
            conexao.close()
    return usuario

def buscar_usuario_por_id(id_usuario):
    """Busca um usuário pelo seu ID."""
    sql = "SELECT * FROM Usuarios WHERE id = %s;"
    conexao = None
    usuario = None
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql, (id_usuario,))
            resultado = cursor.fetchone()
            if resultado:
                usuario = dict(resultado)
    except Exception as e:
        print(f"Erro ao buscar usuário por ID: {e}")
    finally:
        if conexao:
            conexao.close()
    return usuario