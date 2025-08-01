# Arquivo: app.py
# Data da Versão: 30 de Julho de 2025

import os
from flask import Flask, jsonify, request, render_template, send_from_directory

from flask_cors import CORS
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from functools import wraps
from werkzeug.utils import secure_filename
from flask import Flask, jsonify, request, render_template, url_for # <-- Adicione render_template
from markupsafe import Markup

# Importa TODAS as funções de gerenciamento que criamos
from db_manager.gerenciamento_produtos import *
from db_manager.gerenciamento_usuarios import *
from db_manager.gerenciamento_categorias import *
from db_manager.gerenciamento_negocio import *

app = Flask(__name__)
# Habilita o CORS para permitir requisições de outras origens (seu frontend)
CORS(app)
# Em produção, esta chave deve ser longa, aleatória e mantida em segredo.
app.config['SECRET_KEY'] = 'julho-2025-goiania-outlet-projeto-super-secreto'
# Define o diretório para os uploads
app.config['UPLOAD_FOLDER'] = 'uploads'


# --- CONFIGURAÇÃO DO FLASK-LOGIN ---
login_manager = LoginManager()
login_manager.init_app(app)

class User(UserMixin):
    def __init__(self, id, nome, perfil):
        self.id = id
        self.nome = nome
        self.perfil = perfil

@app.template_filter('nl2br')
def nl2br_filter(s):
    """
    Converte quebras de linha em um texto para a tag <br> do HTML.
    """
    if s:
        # Markup() informa ao Jinja2 que esta string é segura para ser renderizada como HTML
        return Markup(s.replace('\n', '<br>'))
    return ''

@login_manager.user_loader
def load_user(user_id):
    dados_usuario = buscar_usuario_por_id(user_id)
    if dados_usuario:
        return User(id=dados_usuario['id'], nome=dados_usuario['nome'], perfil=dados_usuario['perfil'])
    return None

@app.route('/minhas-reservas')
@login_required
def pagina_minhas_reservas():
    id_vendedor = current_user.id
    produtos_reservados = listar_produtos_reservados_por_vendedor(id_vendedor)
    return render_template('minhas_reservas.html', produtos=produtos_reservados)

@app.route('/api/produtos/<int:id_produto>/cancelar-reserva', methods=['POST'])
@login_required
def rota_cancelar_reserva(id_produto):
    """
    Endpoint da API para um vendedor cancelar uma de suas reservas.
    """
    # Pega o ID do vendedor que está logado na sessão
    id_vendedor = current_user.id
    
    sucesso = cancelar_reserva(id_produto, id_vendedor)
    
    if sucesso:
        return jsonify({"mensagem": "Reserva cancelada com sucesso."}), 200
    else:
        # 403 Forbidden é um bom status aqui: o usuário está logado,
        # mas não tem permissão para realizar esta ação neste recurso específico.
        return jsonify({"erro": "Não foi possível cancelar a reserva. Verifique se o produto está realmente reservado por você."}), 403

# --- DECORADORES DE AUTORIZAÇÃO ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"erro": "Login necessário"}), 401
        if current_user.perfil != 'administrador':
            return jsonify({"erro": "Acesso de administrador necessário."}), 403
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
@app.route('/login')
def pagina_login():
    # Esta rota servirá o nosso novo arquivo login.html
    return render_template('login.html')

@app.route('/produto/<int:id_produto>')
@login_required
def pagina_detalhe_produto(id_produto):
    produto = buscar_produto_por_id(id_produto)
    if not produto:
        return "Produto não encontrado", 404

    # Buscar as imagens do produto
    imagens = buscar_imagens_do_produto(id_produto)
    imagens_urls = [url_for('servir_arquivo_upload', filename=img['url_imagem']) for img in imagens]
    
    # Passa tanto os objetos completos (para o loop de thumbnails)
    # quanto a lista de URLs (para o JavaScript)
    return render_template('produto_detalhe.html', 
                           produto=produto, 
                           imagens=imagens, 
                           imagens_urls=imagens_urls)

@app.route('/admin/dashboard')
@admin_required
def pagina_admin_dashboard():
    # Por enquanto, é apenas uma página de boas-vindas para o admin.
    # No futuro, ela terá links para "Gerenciar Produtos", "Ver Relatórios", etc.
    return f"<h1>Painel do Administrador</h1><p>Bem-vindo, {current_user.nome}!</p>"

# --- ROTAS DE AUTENTICAÇÃO E ERRO ---
@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({"erro": "Login necessário para acessar este recurso."}), 401

# Rota para a PÁGINA de Catálogo
@app.route('/catalogo')
@login_required
def pagina_catalogo():
    """
    Renderiza a página de catálogo, processando os filtros da URL.
    """
    # Coleta os filtros da URL (ex: /catalogo?status=disponivel&ram=8)
    filtros = {
        'status': request.args.get('status'),
        'categoria_id': request.args.get('categoria_id', type=int),
        'memoria_ram': request.args.get('memoria_ram', type=int),
        'memoria_interna': request.args.get('memoria_interna', type=int)
    }
    # Remove chaves com valores nulos para não passá-los para a função de busca
    filtros_ativos = {k: v for k, v in filtros.items() if v}

    produtos = listar_produtos_catalogo(filtros_ativos)
    categorias = listar_categorias()
    opcoes_filtro = obter_opcoes_filtro()
    
    return render_template(
        'catalogo.html', 
        produtos=produtos, 
        categorias=categorias, 
        opcoes_filtro=opcoes_filtro,
        filtros_selecionados=filtros # Passa os filtros selecionados de volta para a página
    )

# Rota para a PÁGINA de Cadastro de Produto
@app.route('/admin/produtos/novo')
#@admin_required
def pagina_cadastro_produto():
    """
    Esta rota renderiza o formulário de cadastro, já passando
    a lista de categorias para preencher o <select>.
    """
    categorias = listar_categorias()
    return render_template('cadastro_produto.html', categorias=categorias)

@app.route('/api/login', methods=['POST'])
def rota_login():
    dados = request.get_json()
    if not dados or 'nome' not in dados or 'senha' not in dados:
        return jsonify({"erro": "Requisição inválida."}), 400
        
    usuario_dict = verificar_senha(dados['nome'], dados['senha'])
    if usuario_dict:
        usuario_obj = User(id=usuario_dict['id'], nome=usuario_dict['nome'], perfil=usuario_dict['perfil'])
        login_user(usuario_obj)
        return jsonify({"mensagem": "Login bem-sucedido!", "usuario": {"id": usuario_obj.id, "nome": usuario_obj.nome, "perfil": usuario_obj.perfil}})
    
    return jsonify({"erro": "Credenciais inválidas"}), 401

@app.route('/api/logout', methods=['POST'])
@login_required
def rota_logout():
    logout_user()
    return jsonify({"mensagem": "Logout realizado com sucesso."})

@app.route('/api/status', methods=['GET'])
def rota_status():
    if current_user.is_authenticated:
        return jsonify({"logado": True, "usuario": {"id": current_user.id, "nome": current_user.nome, "perfil": current_user.perfil}})
    return jsonify({"logado": False})

# --- ROTA PÚBLICA (CONSULTA DE ESTOQUE) ---
@app.route('/api/estoque', methods=['GET'])
def rota_estoque_completo():
    return jsonify(listar_produtos_estoque())

# --- ROTAS DO VENDEDOR ---
@app.route('/api/catalogo', methods=['GET'])
@login_required
def rota_catalogo():
    filtros = {'categoria_id': request.args.get('categoria_id', type=int), 'busca_texto': request.args.get('busca_texto', type=str)}
    filtros = {k: v for k, v in filtros.items() if v is not None}
    return jsonify(listar_produtos_catalogo(filtros))

@app.route('/api/produtos/<int:id_produto>', methods=['GET'])
@login_required
def rota_detalhe_produto(id_produto):
    produto = buscar_produto_por_id(id_produto)
    return jsonify(produto) if produto else (jsonify({"erro": "Produto não encontrado"}), 404)

@app.route('/api/produtos/<int:id_produto>/reservar', methods=['POST'])
@login_required
def rota_reservar_produto(id_produto):
    sucesso = reservar_produto(id_produto, current_user.id)
    return jsonify({"mensagem": "Produto reservado"}) if sucesso else (jsonify({"erro": "Não foi possível reservar"}), 400)

@app.route('/api/produtos/<int:id_produto>/vender', methods=['POST'])
@login_required
def rota_registrar_venda(id_produto):
    sucesso = registrar_venda(id_produto, current_user.id)
    return jsonify({"mensagem": "Venda registrada"}) if sucesso else (jsonify({"erro": "Não foi possível registrar a venda"}), 400)

# --- ROTAS DO ADMINISTRADOR ---

# -- Produtos (CRUD) --
@app.route('/api/admin/produtos', methods=['POST'])
@admin_required
def rota_criar_produto():
    try:
        dados_produto = {
            'os': request.form.get('os'),
            'nome_comercial': request.form.get('nome_comercial'),
            'categoria_id': request.form.get('categoria_id', type=int),
            'preco': request.form.get('preco', type=float),
            'descricao': request.form.get('descricao'),
            'modelo_simples': request.form.get('modelo_simples'),
            'sku': request.form.get('sku'),
            'memoria_interna': request.form.get('memoria_interna'),
            'memoria_ram': request.form.get('memoria_ram'),
            'cor': request.form.get('cor')
        }
        
        id_novo_produto = criar_produto(dados_produto)

        imagens = request.files.getlist('images')
        nome_arquivo_capa = request.form.get('capa')

        # Garante que o diretório de uploads (agora com caminho absoluto) exista
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

        ordem_outras_fotos = 1
        for imagem in imagens:
            # --- MUDANÇA PRINCIPAL AQUI ---
            # 1. Verifica se o arquivo é válido e tem um nome
            if imagem and imagem.filename:
                # 2. Limpa o nome do arquivo para torná-lo seguro
                filename = secure_filename(imagem.filename)
                
                caminho_salvo = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                imagem.save(caminho_salvo)
                
                caminho_relativo = os.path.join('uploads', filename).replace("\\", "/")
                
                is_capa = (imagem.filename == nome_arquivo_capa)
                ordem = 0 if is_capa else ordem_outras_fotos
                
                adicionar_imagem(id_novo_produto, filename, ordem)
                
                if not is_capa:
                    ordem_outras_fotos += 1

        produto_criado = buscar_produto_por_id(id_novo_produto)
        return jsonify(produto_criado), 201

    except ValueError as e:
        return jsonify({"erro": str(e)}), 409 
    except Exception as e:
        print(f"ERRO INESPERADO: {e}")
        return jsonify({"erro": "Um erro inesperado ocorreu no servidor."}), 500

@app.route('/api/admin/produtos/<int:id_produto>', methods=['PUT'])
@admin_required
def rota_editar_produto(id_produto):
    sucesso = editar_produto(id_produto, request.get_json())
    return jsonify(buscar_produto_por_id(id_produto)) if sucesso else (jsonify({"erro": "Erro ao atualizar"}), 500)

@app.route('/api/admin/produtos/<int:id_produto>', methods=['DELETE'])
@admin_required
def rota_deletar_produto(id_produto):
    return jsonify({}), 204 if deletar_produto(id_produto) else (jsonify({"erro": "Produto não encontrado"}), 404)

# -- Categorias e Usuários --
@app.route('/api/admin/categorias', methods=['GET'])
@login_required # Pode ser útil para filtros do vendedor também
def rota_listar_categorias():
    return jsonify(listar_categorias())
# Rota para EXIBIR o formulário de edição pré-preenchido
@app.route('/admin/produtos/editar/<int:id_produto>')
@admin_required
def pagina_editar_produto(id_produto):
    """
    Busca os dados de um produto existente e renderiza a página de cadastro,
    passando os dados do produto para preencher o formulário.
    """
    produto = buscar_produto_por_id(id_produto)
    categorias = listar_categorias()
    if not produto:
        # Lidar com o caso de produto não encontrado
        return "Produto não encontrado", 404
    
    # Reutilizamos o mesmo template do cadastro!
    return render_template('cadastro_produto.html', produto=produto, categorias=categorias, edit_mode=True)

# Rota da API para RECEBER os dados do formulário de edição
# Nota: Esta rota ainda não foi criada, mas é o próximo passo lógico
@app.route('/api/admin/produtos/editar/<int:id_produto>', methods=['POST'])
@admin_required
def api_editar_produto(id_produto):
    """
    Recebe os dados atualizados do formulário e chama a função de edição.
    """
    dados_atualizados = request.form.to_dict()
    sucesso = editar_produto(id_produto, dados_atualizados)
    
    if sucesso:
        # Redireciona o usuário de volta para a lista de produtos após a edição
        # Em um app real, usaríamos `redirect` e `url_for`
        return jsonify({"mensagem": "Produto atualizado com sucesso!", "redirect_url": "/admin/produtos"})
    
    return jsonify({"erro": "Falha ao atualizar o produto"}), 500


@app.route('/api/admin/usuarios', methods=['POST'])
@admin_required
def rota_criar_usuario():
    dados = request.get_json()
    id_novo = criar_usuario(dados['nome'], dados['senha'], dados['perfil'])
    return jsonify(buscar_usuario_por_id(id_novo)), 201 if id_novo else (jsonify({"erro": "Erro ao criar usuário"}), 500)
# 2. Adicione esta rota para servir as imagens que foram enviadas
@app.route('/uploads/<path:filename>')
def servir_arquivo_upload(filename):
    """Serve um arquivo da pasta de uploads de forma segura."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# 3. Adicione esta rota principal para a página de gestão de produtos
@app.route('/admin/produtos')
@admin_required
def pagina_admin_produtos():
    """Renderiza a página que lista todos os produtos para o admin."""
    lista_de_produtos = listar_todos_os_produtos_admin()
    return render_template('admin_produtos.html', produtos=lista_de_produtos)


if __name__ == '__main__':
    # host='0.0.0.0' permite que o servidor seja acessível na rede local
    app.run(host='0.0.0.0', port=5000, debug=True)