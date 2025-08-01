# Dentro do arquivo gerenciamento_produtos.py
from db_manager.db_connector import conectar_bd # Importa nossa função de conexão
import psycopg2

# Adicionar em gerenciamento_produtos.py

def listar_todos_os_produtos_admin():
    """Busca todos os produtos para o painel do admin, incluindo os vendidos."""
    sql = """
        SELECT 
            p.*, 
            c.nome AS nome_categoria,
            (SELECT im.url_imagem FROM ImagensProduto im WHERE im.produto_id = p.id ORDER BY im.ordem ASC LIMIT 1) AS imagem_capa
        FROM 
            Produtos p
        JOIN 
            Categorias c ON p.categoria_id = c.id
        ORDER BY 
            p.data_cadastro DESC;
    """
    conexao = None
    produtos = []
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql)
            resultados = cursor.fetchall()
            for row in resultados:
                produtos.append(dict(row))
    except Exception as e:
        print(f"Erro ao listar produtos para admin: {e}")
    finally:
        if conexao:
            conexao.close()
    return produtos

def criar_produto(dados_produto):
    """
    Insere um novo produto no banco de dados.
    AGORA, trata exceções de unicidade de forma específica.
    """
    sql = """
        INSERT INTO Produtos (os, nome_comercial, cor, memoria_interna, memoria_ram, 
                              modelo_simples, sku, preco, descricao, categoria_id)
        VALUES (%(os)s, %(nome_comercial)s, %(cor)s, %(memoria_interna)s, %(memoria_ram)s,
                %(modelo_simples)s, %(sku)s, %(preco)s, %(descricao)s, %(categoria_id)s)
        RETURNING id;
    """
    conexao = None
    id_produto_novo = None
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, dados_produto)
            id_produto_novo = cursor.fetchone()[0]
            conexao.commit()
            print(f"Produto '{dados_produto['nome_comercial']}' criado com sucesso com o ID: {id_produto_novo}")
    
    # --- MUDANÇA IMPORTANTE AQUI ---
    except psycopg2.errors.UniqueViolation as e:
        if conexao:
            conexao.rollback()
        # Se a violação for na chave "produtos_os_key", sabemos qual é o erro.
        if 'produtos_os_key' in str(e):
            # Lança um erro mais claro que a rota da API pode capturar.
            raise ValueError("O número de OS informado já existe no sistema.")
        else:
            # Para outras possíveis violações de unicidade
            raise ValueError("Violação de dado único: " + str(e))
            
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro genérico ao criar produto: {e}")
        # Lança um erro genérico para outros problemas
        raise e
    # --- FIM DA MUDANÇA ---

    finally:
        if conexao:
            conexao.close()
    return id_produto_novo

def buscar_produto_por_id(id_produto):
    """
    Busca e retorna os detalhes de um único produto pelo seu ID.

    Args:
        id_produto (int): O ID do produto a ser buscado.

    Returns:
        dict: Um dicionário com os detalhes do produto, ou None se não for encontrado.
    """
    # A consulta SQL faz um JOIN para trazer o nome da categoria junto
    sql = """
        SELECT 
            p.*, 
            c.nome AS nome_categoria
        FROM 
            Produtos p
        JOIN 
            Categorias c ON p.categoria_id = c.id
        WHERE 
            p.id = %s;
    """
    conexao = None
    produto = None
    try:
        conexao = conectar_bd()
        # Usamos um cursor que retorna resultados como dicionários para facilitar
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql, (id_produto,))
            resultado = cursor.fetchone()
            if resultado:
                produto = dict(resultado)
    except Exception as e:
        print(f"Erro ao buscar produto por ID: {e}")
    finally:
        if conexao:
            conexao.close()
    return produto

def listar_produtos_reservados_por_vendedor(id_vendedor):
    """
    Busca todos os produtos atualmente reservados por um vendedor específico.
    Ordena pela data de expiração da reserva, mostrando as mais próximas primeiro.

    Args:
        id_vendedor (int): O ID do vendedor cujas reservas serão buscadas.

    Returns:
        list: Uma lista de dicionários, onde cada dicionário é um produto reservado.
    """
    sql = """
        SELECT 
            p.id,
            p.os,
            p.nome_comercial,
            p.preco,
            p.reserva_expira_em,
            c.nome AS nome_categoria,
            (SELECT im.url_imagem 
             FROM ImagensProduto im 
             WHERE im.produto_id = p.id 
             ORDER BY im.ordem ASC 
             LIMIT 1) AS imagem_capa
        FROM 
            Produtos p
        JOIN 
            Categorias c ON p.categoria_id = c.id
        WHERE 
            p.status = 'reservado' AND p.reservado_por_id = %s
        ORDER BY 
            p.reserva_expira_em ASC;
    """
    
    conexao = None
    produtos_reservados = []
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            # Passa o id_vendedor como parâmetro para a query de forma segura
            cursor.execute(sql, (id_vendedor,))
            resultados = cursor.fetchall()
            for row in resultados:
                produtos_reservados.append(dict(row))
    except Exception as e:
        print(f"Erro ao listar produtos reservados por vendedor: {e}")
    finally:
        if conexao:
            conexao.close()
            
    return produtos_reservados

def buscar_imagens_do_produto(id_produto):
    """Busca todas as imagens de um produto, ordenadas pela capa primeiro."""
    sql = "SELECT * FROM ImagensProduto WHERE produto_id = %s ORDER BY ordem ASC;"
    conexao = None
    imagens = []
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql, (id_produto,))
            resultados = cursor.fetchall()
            for row in resultados:
                imagens.append(dict(row))
    except Exception as e:
        print(f"Erro ao buscar imagens do produto: {e}")
    finally:
        if conexao:
            conexao.close()
    return imagens

def listar_produtos_catalogo(filtros={}):
    """
    Lista os produtos para o catálogo do vendedor, com filtros dinâmicos.
    AGORA COM MAIS OPÇÕES DE FILTRO.
    """
    sql_base = """
        SELECT 
            p.id, p.nome_comercial, p.preco, p.status,
            p.memoria_interna, p.memoria_ram, p.reservado_por_id,
            c.nome as nome_categoria,
            (SELECT im.url_imagem FROM ImagensProduto im WHERE im.produto_id = p.id ORDER BY im.ordem ASC LIMIT 1) AS imagem_capa
        FROM 
            Produtos p
        JOIN 
            Categorias c ON p.categoria_id = c.id
        WHERE p.status != 'vendido'
    """
    
    condicoes = []
    parametros = []

    if filtros.get('categoria_id'):
        condicoes.append("p.categoria_id = %s")
        parametros.append(filtros['categoria_id'])
    
    if filtros.get('status'):
        condicoes.append("p.status = %s")
        parametros.append(filtros['status'])

    if filtros.get('memoria_ram'):
        condicoes.append("p.memoria_ram = %s")
        parametros.append(filtros['memoria_ram'])

    if filtros.get('memoria_interna'):
        condicoes.append("p.memoria_interna = %s")
        parametros.append(filtros['memoria_interna'])

    if filtros.get('busca_texto'):
        condicoes.append("(p.nome_comercial ILIKE %s OR p.os ILIKE %s)")
        parametros.extend([f"%{filtros['busca_texto']}%", f"%{filtros['busca_texto']}%"])

    if condicoes:
        sql_final = sql_base + " AND " + " AND ".join(condicoes)
    else:
        sql_final = sql_base

    sql_final += " ORDER BY p.data_cadastro DESC;"

    conexao = None
    produtos = []
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql_final, tuple(parametros))
            resultados = cursor.fetchall()
            for row in resultados:
                produtos.append(dict(row))
    except Exception as e:
        print(f"Erro ao listar produtos do catálogo: {e}")
    finally:
        if conexao:
            conexao.close()
    return produtos

def obter_opcoes_filtro():
    # Esta função busca no banco os valores distintos para popular os filtros
    # É uma forma simples de fazer isso.
    opcoes = {
        "memoria_ram": [],
        "memoria_interna": []
    }
    sql_ram = "SELECT DISTINCT memoria_ram FROM Produtos WHERE memoria_ram IS NOT NULL ORDER BY memoria_ram;"
    sql_interna = "SELECT DISTINCT memoria_interna FROM Produtos WHERE memoria_interna IS NOT NULL ORDER BY memoria_interna;"
    
    conexao = conectar_bd()
    if not conexao: return opcoes
    try:
        with conexao.cursor() as cursor:
            cursor.execute(sql_ram)
            opcoes["memoria_ram"] = [row[0] for row in cursor.fetchall()]
            cursor.execute(sql_interna)
            opcoes["memoria_interna"] = [row[0] for row in cursor.fetchall()]
    except Exception as e:
        print(f"Erro ao obter opções de filtro: {e}")
    finally:
        conexao.close()
    return opcoes

def deletar_produto(id_produto):
    """
    Deleta um produto do banco de dados.
    As imagens são deletadas automaticamente graças ao 'ON DELETE CASCADE'.

    Args:
        id_produto (int): O ID do produto a ser deletado.

    Returns:
        bool: True se a deleção foi bem-sucedida, False caso contrário.
    """
    sql = "DELETE FROM Produtos WHERE id = %s;"
    conexao = None
    sucesso = False
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (id_produto,))
            # rowcount retorna o número de linhas afetadas. Se for > 0, funcionou.
            if cursor.rowcount > 0:
                conexao.commit()
                sucesso = True
                print(f"Produto ID {id_produto} deletado com sucesso.")
            else:
                print(f"Nenhum produto encontrado com o ID {id_produto}.")
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao deletar produto: {e}")
    finally:
        if conexao:
            conexao.close()
    return sucesso

# Adicionar em gerenciamento_produtos.py

def listar_produtos_estoque():
    """Função para a tela pública de consulta de estoque."""
    sql = """
        SELECT 
            p.os, p.nome_comercial, p.status, c.nome as nome_categoria, u.nome as reservado_por
        FROM 
            Produtos p
        JOIN 
            Categorias c ON p.categoria_id = c.id
        LEFT JOIN 
            Usuarios u ON p.reservado_por_id = u.id
        ORDER BY 
            p.data_cadastro DESC;
    """
    conexao = None
    produtos = []
    try:
        conexao = conectar_bd()
        with conexao.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            cursor.execute(sql)
            resultados = cursor.fetchall()
            for row in resultados:
                produtos.append(dict(row))
    except Exception as e:
        print(f"Erro ao listar produtos de estoque: {e}")
    finally:
        if conexao:
            conexao.close()
    return produtos

def editar_produto(id_produto, novos_dados):
    """Atualiza as informações de um produto existente."""
    # Constrói a parte SET da query dinamicamente
    set_clause = ", ".join([f"{key} = %s" for key in novos_dados.keys()])
    sql = f"UPDATE Produtos SET {set_clause} WHERE id = %s RETURNING id;"
    
    parametros = list(novos_dados.values())
    parametros.append(id_produto)

    conexao = None
    sucesso = False
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, tuple(parametros))
            if cursor.fetchone():
                conexao.commit()
                sucesso = True
                print(f"Produto ID {id_produto} atualizado com sucesso.")
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao editar produto: {e}")
    finally:
        if conexao:
            conexao.close()
    return sucesso

# Adicionar em gerenciamento_produtos.py
def adicionar_imagem(id_produto, url_imagem, ordem):
    """Salva a referência de uma imagem no banco de dados."""
    sql = "INSERT INTO ImagensProduto (produto_id, url_imagem, ordem) VALUES (%s, %s, %s);"
    conexao = None
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (id_produto, url_imagem, ordem))
            conexao.commit()
    except Exception as e:
        if conexao: conexao.rollback()
        print(f"Erro ao adicionar imagem: {e}")
    finally:
        if conexao: conexao.close()

# Adicionar em um dos seus módulos de gerenciamento
def definir_foto_capa(id_produto, id_imagem_capa):
    """
    Define uma imagem específica como a capa de um produto,
    reordenando as outras.
    """
    # Usamos uma transação para garantir que ambas as atualizações ocorram ou nenhuma ocorra.
    sql_resetar_ordem = "UPDATE ImagensProduto SET ordem = id WHERE produto_id = %s;"
    sql_definir_capa = "UPDATE ImagensProduto SET ordem = 0 WHERE id = %s AND produto_id = %s;"

    conexao = None
    sucesso = False
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            # Passo 1: Reseta a ordem de todas as imagens do produto para um valor não-zero
            cursor.execute(sql_resetar_ordem, (id_produto,))
            # Passo 2: Define a imagem escolhida como ordem 0 (a capa)
            cursor.execute(sql_definir_capa, (id_imagem_capa, id_produto))
            conexao.commit()
            sucesso = True
    except Exception as e:
        if conexao:
            conexao.rollback()
        print(f"Erro ao definir foto de capa: {e}")
    finally:
        if conexao:
            conexao.close()
    return sucesso