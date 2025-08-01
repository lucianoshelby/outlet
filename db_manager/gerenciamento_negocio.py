# Dentro do arquivo gerenciamento_negocio.py
from db_manager.db_connector import conectar_bd

def cancelar_reserva(id_produto, id_vendedor):
    """
    Cancela a reserva de um produto, revertendo seu status para 'disponivel'.

    A operação só é bem-sucedida se o produto estiver de fato
    reservado pelo vendedor que está solicitando o cancelamento.

    Args:
        id_produto (int): O ID do produto.
        id_vendedor (int): O ID do vendedor que está cancelando.

    Returns:
        bool: True se o cancelamento foi bem-sucedido, False caso contrário.
    """
    sql = """
        UPDATE Produtos
        SET 
            status = 'disponivel',
            reservado_por_id = NULL,
            reserva_expira_em = NULL
        WHERE 
            id = %s AND reservado_por_id = %s AND status = 'reservado';
    """
    
    conexao = None
    sucesso = False
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (id_produto, id_vendedor))
            
            # cursor.rowcount retorna o número de linhas afetadas.
            # Se for 1, significa que a atualização funcionou.
            # Se for 0, significa que a condição WHERE não foi satisfeita.
            if cursor.rowcount > 0:
                conexao.commit()
                sucesso = True
                print(f"Reserva do produto {id_produto} cancelada pelo vendedor {id_vendedor}.")
            else:
                conexao.rollback()
                print(f"Tentativa de cancelar reserva do produto {id_produto} pelo vendedor {id_vendedor} falhou. Condições não satisfeitas.")

    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao cancelar reserva: {e}")
    finally:
        if conexao:
            conexao.close()
            
    return sucesso

def reservar_produto(id_produto, id_vendedor):
    """
    Reserva um produto para um vendedor se ele estiver disponível.
    Define a data de expiração da reserva para 24 horas no futuro.
    """
    # Esta consulta verifica se o produto está 'disponivel' antes de atualizar
    # e retorna o status atualizado para confirmação.
    sql = """
        UPDATE Produtos
        SET 
            status = 'reservado',
            reservado_por_id = %s,
            reserva_expira_em = NOW() + INTERVAL '24 hours'
        WHERE 
            id = %s AND status = 'disponivel'
        RETURNING status;
    """
    conexao = None
    sucesso = False
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (id_vendedor, id_produto))
            resultado = cursor.fetchone()
            # Se o resultado não for nulo, a atualização ocorreu com sucesso
            if resultado and resultado[0] == 'reservado':
                conexao.commit()
                sucesso = True
                print(f"Produto {id_produto} reservado para o vendedor {id_vendedor}.")
            else:
                conexao.rollback()
                print(f"Produto {id_produto} não pôde ser reservado (pode já estar reservado ou vendido).")
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao reservar produto: {e}")
    finally:
        if conexao:
            conexao.close()
    return sucesso

def registrar_venda(id_produto, id_vendedor):
    """
    Registra a venda de um produto que foi previamente reservado pelo mesmo vendedor.
    """
    sql = """
        UPDATE Produtos
        SET 
            status = 'vendido',
            vendido_por_id = %s,
            data_venda = NOW(),
            reservado_por_id = NULL,
            reserva_expira_em = NULL
        WHERE 
            id = %s AND status = 'reservado' AND reservado_por_id = %s
        RETURNING status;
    """
    conexao = None
    sucesso = False
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (id_vendedor, id_produto, id_vendedor))
            resultado = cursor.fetchone()
            if resultado and resultado[0] == 'vendido':
                conexao.commit()
                sucesso = True
                print(f"Venda do produto {id_produto} registrada pelo vendedor {id_vendedor}.")
            else:
                conexao.rollback()
                print(f"Venda do produto {id_produto} não pôde ser registrada (verifique se está reservado por este vendedor).")
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao registrar venda: {e}")
    finally:
        if conexao:
            conexao.close()
    return sucesso

def liberar_reservas_expiradas():
    """
    Verifica e libera produtos cuja reserva expirou.
    Esta função deve ser chamada por um processo agendado (cron job).
    """
    sql = """
        UPDATE Produtos
        SET 
            status = 'disponivel',
            reservado_por_id = NULL,
            reserva_expira_em = NULL
        WHERE 
            status = 'reservado' AND reserva_expira_em < NOW()
        RETURNING id;
    """
    conexao = None
    produtos_liberados = []
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql)
            resultados = cursor.fetchall()
            conexao.commit()
            if resultados:
                produtos_liberados = [row[0] for row in resultados]
                print(f"Reservas expiradas liberadas para os produtos: {produtos_liberados}")
            else:
                print("Nenhuma reserva expirada encontrada.")
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao liberar reservas expiradas: {e}")
    finally:
        if conexao:
            conexao.close()
    return produtos_liberados