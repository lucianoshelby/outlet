# Em um arquivo como db_conector.py
import psycopg2

def conectar_bd():
    """
    Estabelece e retorna uma conexão com o banco de dados PostgreSQL.
    """
    try:
        conexao = psycopg2.connect(
            dbname="outlet_db",
            user="outlet_user",
            password="nucleo_2022", # A senha que você definiu
            host="localhost",
            port="5432"
        )
        return conexao
    except psycopg2.Error as e:
        print(f"Erro ao conectar ao PostgreSQL: {e}")
        return None