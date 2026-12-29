from flask import Flask, jsonify, request, send_from_directory, render_template, session, redirect
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
import os
import uuid
import requests
import psycopg2
from psycopg2.extras import RealDictCursor



# ====================================================
# CONFIGURAÇÃO
# ====================================================
load_dotenv(override=False)

app = Flask(__name__)
CORS(app)
app.secret_key = 'sati-imobiliaria-2026'   # ← COLOCA AQUI!


# Configuração do Cloudinary para armazenar as novas fotos





# Pasta onde as fotos serão salvas
UPLOAD_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..",
    "uploads"
)

UPLOAD_FOLDER = os.path.abspath(UPLOAD_FOLDER)
print("PASTA DAS FOTOS:", UPLOAD_FOLDER)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",   
    "webp"
}


# ====================================================
# CONEXÃO COM O POSTGRESQL
# ====================================================
def conectar_banco():
    return psycopg2.connect(
        host=os.getenv("PG_HOST"),
        port=int(os.getenv("PG_PORT", "5432")),
        user=os.getenv("PG_USER"),
        password=os.getenv("PG_PASSWORD"),
        dbname=os.getenv("PG_DATABASE"),
        sslmode="require",
        connect_timeout=15
    )



# ====================================================
# FUNÇÃO AUXILIAR — VERIFICAR SE ESTÁ LOGADO
# ====================================================
def esta_logado():
    return session.get('logado', False)


# ====================================================
# VERIFICAR EXTENSÃO DA FOTO
# ====================================================

def arquivo_permitido(nome):
    return (
        "." in nome
        and nome.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# ====================================================
# 🚪 SISTEMA DE LOGIN
# ====================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '')
        senha = request.form.get('senha', '')
        
        if email == 'marcosclmoscoso@hotmail.com' and senha == 'Moscoso123':
            session['logado'] = True
            return redirect('/dashboard')
        
        return render_template('login.html', erro="E-mail ou senha incorretos!")
    
    return render_template('login.html')


@app.route('/sair')
def sair():
    session.clear()
    return redirect('/login')


# ====================================================
# 🛡️ ROTAS PROTEGIDAS — PÁGINAS HTML DO ADMIN
# ====================================================
def esta_logado():
    return session.get('logado', False)

@app.route('/dashboard')
def pagina_dashboard():
    if not esta_logado():
        return redirect('/login')
    return render_template('dashboard.html')

# ====================================================
# VISITAS — EXIBIR PÁGINA
# ====================================================

@app.route('/visitas')
def pagina_visitas():

    if not esta_logado():
        return redirect('/login')

    return render_template('visitas.html')

# ====================================================
# VISITAS — LISTAR
# ====================================================
# ====================================================
# VISITAS — CADASTRAR
# ====================================================
@app.route('/api/visitas', methods=['GET'])
def listar_visitas():

    if not esta_logado():
        return jsonify({"erro": "Acesso não autorizado."}), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                v.id,
                v.cliente_id,
                v.imovel_id,
                c.nome AS cliente_nome,
                i.titulo AS imovel_titulo,
                v.data_visita::text AS data_visita,
                v.horario::text AS horario,
                v.status,
                v.observacoes
            FROM visitas v
            JOIN clientes c ON c.id = v.cliente_id
            JOIN imoveis i ON i.id = v.imovel_id
            ORDER BY v.data_visita, v.horario
        """)

        visitas = cursor.fetchall()

        return jsonify(visitas), 200

    except psycopg2.Error as erro:
        print("Erro ao listar visitas:", erro)

        return jsonify({
            "erro": "Não foi possível consultar as visitas."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()

@app.route('/api/visitas', methods=['POST'])
def cadastrar_visita():

    if not esta_logado():
        return jsonify({"erro": "Acesso não autorizado."}), 401

    dados = request.get_json(silent=True) or {}

    cliente_id = dados.get('cliente_id')
    imovel_id = dados.get('imovel_id')
    data_visita = dados.get('data_visita')
    horario = dados.get('horario')
    status = dados.get('status', 'Agendada')
    observacoes = dados.get('observacoes', '')

    if not all([cliente_id, imovel_id, data_visita, horario]):
        return jsonify({
            "erro": "Preencha os campos obrigatórios."
        }), 400

    if status not in ['Agendada', 'Realizada', 'Cancelada']:
        return jsonify({"erro": "Status inválido."}), 400

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute("""
            INSERT INTO visitas (
                cliente_id, imovel_id, data_visita,
                horario, status, observacoes
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            cliente_id, imovel_id, data_visita,
            horario, status, observacoes
        ))

        visita_id = cursor.fetchone()[0]
        conexao.commit()

        return jsonify({
            "mensagem": "Visita agendada com sucesso!",
            "id": visita_id
        }), 201

    except psycopg2.Error as erro:
        if conexao:
            conexao.rollback()

        print("Erro ao cadastrar visita:", erro)

        return jsonify({
            "erro": "Não foi possível cadastrar a visita."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()
# ====================================================
# LISTAR CLIENTES
# ====================================================

@app.route('/api/clientes', methods=['GET'])
def listar_clientes():

    if not esta_logado():
        return jsonify({"erro": "Acesso não autorizado."}), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT id, nome, cpf, email, telefone,
                   endereco, observacoes, criado_em
            FROM clientes
            ORDER BY id DESC
        """)

        clientes = cursor.fetchall()

        return jsonify(clientes), 200

    except psycopg2.Error as erro:
        print("Erro ao listar clientes:", erro)

        return jsonify({
            "erro": "Não foi possível consultar os clientes."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


# ====================================================
# EXCLUIR CLIENTE
# ====================================================

@app.route('/api/clientes/<int:cliente_id>', methods=['DELETE'])
def excluir_cliente(cliente_id):

    if not esta_logado():
        return jsonify({"erro": "Acesso não autorizado."}), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute(
            "DELETE FROM clientes WHERE id = %s",
            (cliente_id,)
        )

        if cursor.rowcount == 0:
            conexao.rollback()
            return jsonify({
                "erro": "Cliente não encontrado."
            }), 404

        conexao.commit()

        return jsonify({
            "mensagem": "Cliente excluído com sucesso!"
        }), 200

    except psycopg2.Error as erro:
        if conexao:
            conexao.rollback()

        print("Erro ao excluir cliente:", erro)

        return jsonify({
            "erro": "Não foi possível excluir o cliente."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()
# ====================================================
# PÁGINA DE GERENCIAMENTO DE IMÓVEIS
# ====================================================

@app.route('/gerenciar-imoveis')
def pagina_gerenciar_imoveis():

    if not esta_logado():
        return redirect('/login')

    return render_template('gerenciar-imoveis.html')

# ====================================================
# PÁGINA DE GERENCIAMENTO DE IMÓVEIS
# ==============================================



@app.route('/cadastrar-imovel')
def pagina_cadastrar_imovel():
    if not esta_logado():
        return redirect('/login')
    return render_template('cadastrar-imovel.html')


@app.route('/leads')
def pagina_leads():
    if not esta_logado():
        return redirect('/login')
    return render_template('leads.html')
# ====================================================
# CLIENTES — EXIBIR PÁGINA
# ====================================================

@app.route('/clientes')
def pagina_clientes():

    if not esta_logado():
        return redirect('/login')

    return render_template('clientes.html')


# ====================================================
# TESTE DA API
# ====================================================

@app.route("/")
def inicio():
    return jsonify({
        "mensagem": "API da imobiliária funcionando!"
    })


# ====================================================
# TESTE DO POSTGRESQL
# ====================================================

@app.route("/teste-banco")
def teste_banco():
    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute("SELECT version()")
        resultado = cursor.fetchone()

        return jsonify({
            "mensagem": "PostgreSQL conectado com sucesso!",
            "versao": resultado[0]
        })

    except Exception as erro:
        return jsonify({
            "erro": str(erro)
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


# ====================================================
# DISPONIBILIZAR FOTOS
# ====================================================

@app.route("/uploads/<path:nome_arquivo>")
def servir_foto(nome_arquivo):
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        nome_arquivo
    )


# ====================================================
# CADASTRAR IMÓVEL + FOTOS — continua público pela API
# ====================================================
import os
from flask import request, jsonify
import requests

@app.route("/imoveis", methods=["POST"])
def cadastrar_imovel():
    conexao = None
    cursor = None

    try:
        # --------------------------------------------
        # DADOS DO FORMULÁRIO
        # --------------------------------------------
        dados = request.form

        titulo = dados.get("titulo", "")
        tipo = dados.get("tipo", "")
        negocio = dados.get("negocio", "")
        preco = dados.get("preco", "")
        cidade = dados.get("cidade", "")
        bairro = dados.get("bairro", "")
        quartos = int(dados.get("quartos", 0))
        banheiros = int(dados.get("banheiros", 0))
        vagas = int(dados.get("vagas", 0))
        descricao = dados.get("descricao", "")
        destaque = dados.get("destaque", "false").lower() == "true"

        # --------------------------------------------
        # CONEXÃO
        # --------------------------------------------
        conexao = conectar_banco()
        cursor = conexao.cursor()

        # --------------------------------------------
        # CADASTRAR IMÓVEL
        # --------------------------------------------
        sql_imovel = """
        INSERT INTO imoveis (
            titulo, tipo, negocio, preco, cidade, bairro, 
            quartos, banheiros, vagas, descricao, destaque
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        valores_imovel = (
            titulo, tipo, negocio, preco, cidade, bairro, 
            quartos, banheiros, vagas, descricao, destaque
        )

        cursor.execute(sql_imovel + " RETURNING id", valores_imovel)
        novo_id = cursor.fetchone()[0]

        # --------------------------------------------
        # FOTOS
        # --------------------------------------------
        lista_arquivos = request.files.getlist("fotos")
        caminhos_fotos = []

        for arquivo in lista_arquivos:
            if arquivo and arquivo.filename:
                if not arquivo_permitido(arquivo.filename):
                    continue

                # Ler os bytes da imagem para enviar ao ImgBB
                img_bytes = arquivo.read()

                url_imgbb = "https://api.imgbb.com/1/upload"
                chave_api = os.getenv("IMGBB_API_KEY")

                parametros = {
                    "key": chave_api
                }

                arquivos_envio = {
                    "image": img_bytes
                }

                resposta = requests.post(
                    url_imgbb,
                    params=parametros,
                    files=arquivos_envio,
                    timeout=15
                )
                
                resposta_json = resposta.json()
                print("Resposta que veio do ImgBB", resposta_json)

                if not resposta_json.get("success"):
                    raise Exception("Falha ao fazer upload da imagem para o ImgBB.")

                caminho_banco = resposta_json["data"]["url"]

                if not caminho_banco:
                    raise Exception("O ImgBB não retornou o endereço da foto.")

                sql_foto = """
                INSERT INTO fotos_imoveis (imovel_id, caminho)
                VALUES (%s, %s)
                """

                cursor.execute(sql_foto, (novo_id, caminho_banco))
                caminhos_fotos.append(caminho_banco)

        # --------------------------------------------
        # CONFIRMAR
        # --------------------------------------------
        conexao.commit()

        return jsonify({
            "mensagem": "Imóvel cadastrado com sucesso!",
            "id": novo_id,
            "fotos": caminhos_fotos
        }), 201

    except Exception as erro:
        if conexao:
            conexao.rollback()

        return jsonify({
            "erro": str(erro)
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


# ====================================================
# LISTAR IMÓVEIS — continua público pela API
# ====================================================

@app.route("/imoveis", methods=["GET"])
def listar_imoveis():

    conexao = None
    cursor = None
    cursor_fotos = None

    try:

        conexao = conectar_banco()

        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        sql = """
        SELECT
            id,
            titulo,
            tipo,
            negocio,
            preco,
            cidade,
            bairro,
            quartos,
            banheiros,
            vagas,
            descricao,
            destaque
        FROM imoveis
        ORDER BY id DESC
        """

        cursor.execute(sql)

        imoveis = cursor.fetchall()

        # --------------------------------------------
        # BUSCAR FOTOS
        # --------------------------------------------

        cursor_fotos = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        sql_fotos = """
        SELECT
            id,
            imovel_id,
            caminho
        FROM fotos_imoveis
        WHERE imovel_id = %s
        ORDER BY id ASC
        """

        for imovel in imoveis:

            cursor_fotos.execute(
                sql_fotos,
                (imovel["id"],)
            )

            fotos = cursor_fotos.fetchall()

            imovel["fotos"] = [
                foto["caminho"]
                for foto in fotos
            ]

        return jsonify(imoveis), 200

    except psycopg2.Error as erro:

        print("Erro ao listar imóveis:", erro)

        return jsonify({
            "erro": "Não foi possível buscar os imóveis."
        }), 500

    finally:

        if cursor_fotos:
            cursor_fotos.close()

        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# ====================================================
# EXCLUIR IMÓVEL
# ====================================================

@app.route(
    "/imoveis/<int:imovel_id>",
    methods=["DELETE"]
)
def excluir_imovel(imovel_id):

    conexao = None
    cursor = None

    try:

        conexao = conectar_banco()

        cursor = conexao.cursor()


        sql = """
        DELETE FROM imoveis
        WHERE id = %s
        """


        cursor.execute(
            sql,
            (imovel_id,)
        )


        if cursor.rowcount == 0:

            conexao.rollback()

            return jsonify({
                "erro": "Imóvel não encontrado."
            }), 404


        conexao.commit()


        return jsonify({
            "mensagem":
                "Imóvel excluído com sucesso!"
        }), 200


    except psycopg2.Error as erro:

        if conexao:
            conexao.rollback()


        return jsonify({
            "erro": str(erro)
        }), 500


    finally:

        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# ====================================================
# RECEBER CONTATOS DO SITE — PÚBLICO
# ====================================================


@app.route('/leads', methods=['POST'])
def cadastrar_lead():
    dados = request.get_json(silent=True) or {}

    nome = (dados.get('nome') or '').strip()
    email = (dados.get('email') or '').strip()
    telefone = (dados.get('telefone') or '').strip()
    interesse = (dados.get('interesse') or '').strip()
    mensagem = (dados.get('mensagem') or '').strip()

    if not nome or not email:
        return jsonify({
            'erro': 'Preencha o nome e o e-mail.'
        }), 400

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        sql = """
            INSERT INTO leads
                (nome, email, telefone, interesse, mensagem)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(sql, (
            nome,
            email,
            telefone,
            interesse,
            mensagem
        ))

        conexao.commit()

        return jsonify({
            'mensagem': 'Contato salvo com sucesso!'
        }), 201

    except psycopg2.Error as erro:
        if conexao:
            conexao.rollback()

        print('Erro ao salvar lead:', erro)

        return jsonify({
            'erro': 'Não foi possível salvar o contato.'
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


# ====================================================
# LISTAR LEADS — PROTEGIDA POR LOGIN
# ====================================================

@app.route('/api/leads', methods=['GET'])
def listar_leads():

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        sql = """
            SELECT id, nome, email, telefone, interesse, mensagem
            FROM leads
            ORDER BY id DESC
        """

        cursor.execute(sql)
        leads = cursor.fetchall()

        return jsonify(leads), 200

    except psycopg2.Error as erro:
        print("Erro ao consultar leads:", erro)

        return jsonify({
            "erro": "Não foi possível consultar os contatos."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()

        # ====================================================
# CONTRATOS — EXIBIR PÁGINA
# ====================================================

@app.route('/contratos')
def pagina_contratos():

    if not esta_logado():
        return redirect('/login')

    return render_template('contratos.html')


# ====================================================
# LISTAR CONTRATOS
# ====================================================

@app.route('/api/contratos', methods=['GET'])
def listar_contratos():

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        sql = """
            SELECT
                c.id,
                c.imovel_id,
                c.cliente_nome,
                c.cliente_email,
                c.cliente_telefone,
                c.tipo,
                c.valor,
                c.data_inicio,
                c.data_fim,
                c.status,
                c.observacoes,
                i.titulo AS imovel_titulo
            FROM contratos c
            LEFT JOIN imoveis i
                ON c.imovel_id = i.id
            ORDER BY c.id DESC
        """

        cursor.execute(sql)
        contratos = cursor.fetchall()

        return jsonify(contratos), 200

    except psycopg2.Error as erro:

        print("Erro ao listar contratos:", erro)

        return jsonify({
            "erro": "Não foi possível consultar os contratos."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# ====================================================
# CADASTRAR CONTRATO
# ====================================================

@app.route('/api/contratos', methods=['POST'])
def cadastrar_contrato():

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    dados = request.get_json(silent=True) or {}

    cliente_nome = (dados.get('cliente_nome') or '').strip()
    cliente_email = (dados.get('cliente_email') or '').strip()
    cliente_telefone = (dados.get('cliente_telefone') or '').strip()
    tipo = (dados.get('tipo') or '').strip()
    valor = dados.get('valor')
    imovel_id = dados.get('imovel_id') or None
    data_inicio = dados.get('data_inicio') or None
    data_fim = dados.get('data_fim') or None
    status = dados.get('status') or 'Pendente'
    observacoes = (dados.get('observacoes') or '').strip()

    if not cliente_nome or not valor or tipo not in ('Venda', 'Aluguel'):
        return jsonify({
            "erro": "Preencha o cliente, o valor e o tipo de contrato."
        }), 400

    if status not in ('Pendente', 'Ativo', 'Encerrado'):
        return jsonify({
            "erro": "Situação do contrato inválida."
        }), 400

    try:
        valor = float(valor)

        if valor <= 0:
            raise ValueError()

        if imovel_id is not None:
            imovel_id = int(imovel_id)

    except (ValueError, TypeError):
        return jsonify({
            "erro": "Informe um valor válido e um imóvel válido."
        }), 400

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        sql = """
            INSERT INTO contratos (
                imovel_id,
                cliente_nome,
                cliente_email,
                cliente_telefone,
                tipo,
                valor,
                data_inicio,
                data_fim,
                status,
                observacoes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """

        cursor.execute(sql, (
            imovel_id,
            cliente_nome,
            cliente_email,
            cliente_telefone,
            tipo,
            valor,
            data_inicio,
            data_fim,
            status,
            observacoes
        ))

        novo_id = cursor.fetchone()[0]

        conexao.commit()

        return jsonify({
            "mensagem": "Contrato cadastrado com sucesso!",
            "id": novo_id
        }), 201

    except psycopg2.Error as erro:

        if conexao:
            conexao.rollback()

        print("Erro ao cadastrar contrato:", erro)

        return jsonify({
            "erro": "Não foi possível cadastrar o contrato."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# ====================================================
# EXCLUIR CONTRATO
# ====================================================

@app.route('/api/contratos/<int:id>', methods=['DELETE'])
def excluir_contrato(id):

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute(
            "DELETE FROM contratos WHERE id = %s",
            (id,)
        )

        if cursor.rowcount == 0:
            return jsonify({
                "erro": "Contrato não encontrado."
            }), 404

        conexao.commit()

        return jsonify({
            "mensagem": "Contrato excluído com sucesso!"
        }), 200

    except psycopg2.Error as erro:

        if conexao:
            conexao.rollback()

        print("Erro ao excluir contrato:", erro)

        return jsonify({
            "erro": "Não foi possível excluir o contrato."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close() 
    
# ====================================================
# FINANCEIRO — PROTEGIDO POR LOGIN
# ====================================================

@app.route('/financeiro')
def pagina_financeiro():

    if not esta_logado():
        return redirect('/login')

    return render_template('financeiro.html')


# ====================================================
# LISTAR LANÇAMENTOS FINANCEIROS
# ====================================================

@app.route('/api/financeiro', methods=['GET'])
def listar_financeiro():

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        sql = """
            SELECT
                id,
                descricao,
                tipo,
                categoria,
                valor,
                data_vencimento,
                data_pagamento,
                status,
                contrato_id,
                observacoes
            FROM financeiro
            ORDER BY id DESC
        """

        cursor.execute(sql)
        lancamentos = cursor.fetchall()

        return jsonify(lancamentos), 200

    except psycopg2.Error as erro:

        print("Erro ao consultar financeiro:", erro)

        return jsonify({
            "erro": "Não foi possível consultar os lançamentos."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# ====================================================
# CADASTRAR LANÇAMENTO FINANCEIRO
# ====================================================

@app.route('/api/financeiro', methods=['POST'])
def cadastrar_financeiro():

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    dados = request.get_json(silent=True) or {}

    descricao = (dados.get('descricao') or '').strip()
    tipo = (dados.get('tipo') or '').strip()
    categoria = (dados.get('categoria') or '').strip()
    valor = dados.get('valor')
    data_vencimento = dados.get('data_vencimento') or None
    data_pagamento = dados.get('data_pagamento') or None
    status = (dados.get('status') or 'Pendente').strip()
    contrato_id = dados.get('contrato_id') or None
    observacoes = (dados.get('observacoes') or '').strip()

    if not descricao or valor is None or valor == '':
        return jsonify({
            "erro": "Informe a descrição e o valor."
        }), 400

    if tipo not in ['Receita', 'Despesa']:
        return jsonify({
            "erro": "Tipo de lançamento inválido."
        }), 400

    if status not in ['Pendente', 'Pago', 'Recebido']:
        return jsonify({
            "erro": "Situação inválida."
        }), 400

    try:
        valor = float(valor)

        if valor <= 0:
            raise ValueError()

        if contrato_id is not None:
            contrato_id = int(contrato_id)

    except (ValueError, TypeError):
        return jsonify({
            "erro": "Informe um valor válido e maior que zero."
        }), 400

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor(
            cursor_factory=RealDictCursor
        )

        sql = """
            INSERT INTO financeiro (
                descricao,
                tipo,
                categoria,
                valor,
                data_vencimento,
                data_pagamento,
                status,
                contrato_id,
                observacoes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """

        cursor.execute(sql, (
            descricao,
            tipo,
            categoria or None,
            valor,
            data_vencimento,
            data_pagamento,
            status,
            contrato_id,
            observacoes or None
        ))

        novo_lancamento = cursor.fetchone()

        conexao.commit()

        return jsonify({
            "mensagem": "Lançamento financeiro cadastrado com sucesso!",
            "id": novo_lancamento['id']
        }), 201

    except psycopg2.Error as erro:

        if conexao:
            conexao.rollback()

        print("Erro ao cadastrar lançamento:", erro)

        return jsonify({
            "erro": "Não foi possível cadastrar o lançamento."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# ====================================================
# EXCLUIR LANÇAMENTO FINANCEIRO
# ====================================================

@app.route('/api/financeiro/<int:id>', methods=['DELETE'])
def excluir_financeiro(id):

    if not esta_logado():
        return jsonify({
            "erro": "Acesso não autorizado."
        }), 401

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor()

        cursor.execute(
            "DELETE FROM financeiro WHERE id = %s",
            (id,)
        )

        if cursor.rowcount == 0:
            return jsonify({
                "erro": "Lançamento não encontrado."
            }), 404

        conexao.commit()

        return jsonify({
            "mensagem": "Lançamento excluído com sucesso!"
        }), 200

    except psycopg2.Error as erro:

        if conexao:
            conexao.rollback()

        print("Erro ao excluir lançamento:", erro)

        return jsonify({
            "erro": "Não foi possível excluir o lançamento."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()
    



if __name__ == "__main__":
    app.run(debug=True)