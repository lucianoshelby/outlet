import time
from datetime import datetime
import sys
import os

# Adiciona o diretório pai ao path para permitir importações relativas
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Importa todas as funções dos nossos módulos de gerenciamento
from db_manager.gerenciamento_usuarios import criar_usuario, verificar_senha
from db_manager.gerenciamento_categorias import listar_categorias
from db_manager.gerenciamento_produtos import (
    criar_produto,
    buscar_produto_por_id,
    listar_produtos_catalogo,
    deletar_produto
)
from db_manager.gerenciamento_negocio import (
    reservar_produto,
    registrar_venda,
    liberar_reservas_expiradas
)

# --- Funções Auxiliares para o Teste ---
def imprimir_titulo(texto):
    """Função para deixar o output do teste mais bonito."""
    print("\n" + "=" * 50)
    print(f"  {texto.upper()}")
    print("=" * 50)

def simular_expiracao_reserva(id_produto):
    """
    ATENÇÃO: Função de teste para "enganar" o sistema, forçando uma reserva a expirar.
    Isso é feito apenas para fins de teste, para não termos que esperar 24 horas.
    """
    from db_connector import conectar_bd
    print(f"\n[TESTE] Forçando a expiração da reserva para o produto ID {id_produto}...")
    sql = "UPDATE Produtos SET reserva_expira_em = NOW() - INTERVAL '1 second' WHERE id = %s"
    conexao = None
    try:
        conexao = conectar_bd()
        with conexao.cursor() as cursor:
            cursor.execute(sql, (id_produto,))
            conexao.commit()
        print("[TESTE] Expiração forçada com sucesso.")
    except Exception as e:
        print(f"[TESTE] Erro ao forçar expiração: {e}")
    finally:
        if conexao:
            conexao.close()


# --- Roteiro Principal do Teste ---
if __name__ == "__main__":
    imprimir_titulo("Iniciando Teste Completo do Sistema Outlet")

    # --- CENÁRIO 1: SETUP INICIAL (ADMINISTRADOR) ---
    imprimir_titulo("Cenário 1: Setup de Usuários e Categorias")
    
    print("1.1 - Criando usuários...")
    id_admin = criar_usuario("admin", "senhaforte123", "administrador")
    id_vendedor_ana = criar_usuario("ana", "senha1", "vendedor")
    id_vendedor_joao = criar_usuario("joao", "senha2", "vendedor")

    print("\n1.2 - Verificando login do vendedor 'ana'...")
    usuario_verificado = verificar_senha("ana", "senha1")
    if usuario_verificado:
        print(f"SUCESSO: Login de '{usuario_verificado['nome']}' verificado.")
    else:
        print("FALHA: Login de 'ana' falhou.")

    print("\n1.3 - Listando categorias...")
    categorias = listar_categorias()
    if categorias:
        print(f"SUCESSO: {len(categorias)} categorias encontradas.")
        # Vamos pegar o ID da categoria 'Notebook' e 'Celular' para usar depois
        id_cat_notebook = next((cat['id'] for cat in categorias if cat['nome'] == 'Notebook'), None)
        id_cat_celular = next((cat['id'] for cat in categorias if cat['nome'] == 'Celular'), None)
    else:
        print("FALHA: Nenhuma categoria encontrada.")

    # --- CENÁRIO 2: CADASTRO DE PRODUTOS (ADMINISTRADOR) ---
    imprimir_titulo("Cenário 2: Cadastro de Produtos")
    
    print("2.1 - Cadastrando um Notebook...")
    dados_note = {
        'os': 'OS-101', 'nome_comercial': 'Notebook Gamer SuperPower', 'preco': 5500.00,
        'categoria_id': id_cat_notebook, 'descricao': 'Notebook para jogos pesados', 'cor': 'Preto',
        'memoria_interna': '1TB SSD', 'memoria_ram': '16GB', 'modelo_simples': 'SP-X1000', 'sku': 'SPX1000-1TB-16GB-BR'
    }
    id_produto_note = criar_produto(dados_note)
    
    print("\n2.2 - Cadastrando um Celular...")
    dados_cel = {
        'os': 'OS-202', 'nome_comercial': 'Celular UltraPhone 5G', 'preco': 3200.50,
        'categoria_id': id_cat_celular, 'descricao': 'Celular com câmera de alta resolução', 'cor': 'Azul',
        'memoria_interna': '256GB', 'memoria_ram': '8GB', 'modelo_simples': 'UP-5G', 'sku': 'UP5G-256-8GB-AZ'
    }
    id_produto_cel = criar_produto(dados_cel)

    print(f"\n2.3 - Buscando o notebook (ID: {id_produto_note}) para confirmar o cadastro...")
    produto_buscado = buscar_produto_por_id(id_produto_note)
    if produto_buscado and produto_buscado['nome_comercial'] == 'Notebook Gamer SuperPower':
        print(f"SUCESSO: Notebook encontrado. Categoria: '{produto_buscado['nome_categoria']}'.")
    else:
        print("FALHA: Não foi possível buscar o produto recém-criado.")

    # --- CENÁRIO 3: FLUXO DE VENDA (VENDEDORES) ---
    imprimir_titulo("Cenário 3: Fluxo de Venda")
    
    print("\n3.1 - Vendedora 'ana' consultando o catálogo...")
    catalogo_inicial = listar_produtos_catalogo()
    print(f"Itens disponíveis no catálogo: {len(catalogo_inicial)}")
    for p in catalogo_inicial: print(f"  - {p['nome_comercial']} (Status: {p['status']})")
    
    print(f"\n3.2 - Vendedora 'ana' (ID: {id_vendedor_ana}) reserva o Notebook (ID: {id_produto_note})...")
    sucesso_reserva = reservar_produto(id_produto_note, id_vendedor_ana)
    if sucesso_reserva:
        print("SUCESSO: Reserva realizada.")
    else:
        print("FALHA: Reserva não efetuada.")
    
    print("\n3.3 - Consultando o catálogo novamente para ver a mudança de status...")
    catalogo_pos_reserva = listar_produtos_catalogo()
    for p in catalogo_pos_reserva: print(f"  - {p['nome_comercial']} (Status: {p['status']})")
    
    print(f"\n3.4 - Vendedora 'ana' registra a venda do Notebook (ID: {id_produto_note})...")
    sucesso_venda = registrar_venda(id_produto_note, id_vendedor_ana)
    if sucesso_venda:
        print("SUCESSO: Venda registrada.")
    else:
        print("FALHA: Venda não efetuada.")

    print("\n3.5 - Consultando o catálogo final. O Notebook não deve mais aparecer...")
    catalogo_final = listar_produtos_catalogo()
    print(f"Itens disponíveis no catálogo: {len(catalogo_final)}")
    for p in catalogo_final: print(f"  - {p['nome_comercial']}")

    # --- CENÁRIO 4: RESERVA EXPIRADA (SISTEMA) ---
    imprimir_titulo("Cenário 4: Teste de Reserva Expirada")

    print(f"\n4.1 - Vendedor 'joao' (ID: {id_vendedor_joao}) reserva o Celular (ID: {id_produto_cel})...")
    reservar_produto(id_produto_cel, id_vendedor_joao)
    produto_cel_info = buscar_produto_por_id(id_produto_cel)
    print(f"Status atual do Celular: {produto_cel_info['status']}")
    
    # Este passo é uma simulação para fins de teste
    simular_expiracao_reserva(id_produto_cel)
    time.sleep(1) # Pequena pausa para garantir que o tempo passou

    print("\n4.2 - Executando a rotina de sistema para liberar reservas expiradas...")
    liberar_reservas_expiradas()

    print("\n4.3 - Verificando o status do Celular. Deve ter voltado para 'disponivel'...")
    produto_cel_info_final = buscar_produto_por_id(id_produto_cel)
    if produto_cel_info_final and produto_cel_info_final['status'] == 'disponivel':
        print(f"SUCESSO: Status do Celular agora é '{produto_cel_info_final['status']}'.")
    else:
        print(f"FALHA: O status do Celular é '{produto_cel_info_final['status'] if produto_cel_info_final else 'N/A'}'.")

    # --- CENÁRIO 5: LIMPEZA ---
    imprimir_titulo("Cenário 5: Limpeza (Deleção)")
    print(f"\n5.1 - Deletando o produto Celular (ID: {id_produto_cel})...")
    sucesso_delete = deletar_produto(id_produto_cel)
    if sucesso_delete:
        print("SUCESSO: Produto deletado.")
        produto_deletado = buscar_produto_por_id(id_produto_cel)
        if not produto_deletado:
            print("Confirmação: Produto não foi mais encontrado no banco.")
        else:
            print("ERRO DE CONFIRMAÇÃO: Produto ainda existe.")
    else:
        print("FALHA: Não foi possível deletar o produto.")

    imprimir_titulo("Teste Concluído")