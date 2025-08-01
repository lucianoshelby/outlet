# Dentro do arquivo gerenciamento_categorias.py
from db_manager.db_connector import conectar_bd
import psycopg2

def listar_categorias():
    """
    Busca e retorna todas as categorias do banco de dados.

    Returns:
        list: Uma lista de dicionários, cada um representando uma categoria.
    """
    sql = "SELECT id, nome FROM Categorias ORDER BY nome;"
    conexao = None
    categorias = []
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql)
            resultados = cursor.fetchall()
            for row in resultados:
                categorias.append(dict(row))
    except Exception as e:
        print(f"Erro ao listar categorias: {e}")
    finally:
        if conexao:
            conexao.close()
    return categorias