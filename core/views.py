import html
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from produtos.models import Produto
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django.http import JsonResponse, HttpResponse
import random
import tempfile
import zipfile
import requests
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from clientes.models import Cliente, ClienteHistorico
from django.utils import timezone
from accounts.models import PerfilUsuario
from accounts.tokens import localizar_token_planilha
from groq import Groq
from django.core.management import call_command
from django.contrib import messages
from django.conf import settings
import json
import re
import os
import urllib
from .ia.conhecimento import CONHECIMENTO_SISTEMA
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.exceptions import ValidationError
from django.db import transaction
from django.views.decorators.http import require_POST, require_GET
from datetime import datetime, date
import logging
import uuid
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.csrf import csrf_protect
from accounts.models import TokenPlanilha
from cadastrar_produtos_massa.views import validar_planilha_produtos
from openpyxl import load_workbook
from .models import AvaliacaoAssistenteIA
from django.contrib.auth.password_validation import validate_password
from django.utils.crypto import get_random_string
from cadastrar_usuarios_massa.views import (
    carregar_dados_existentes,
    verificar_duplicidade,
    formatar_cpf,
    formatar_cnpj,
    formatar_rg,
    formatar_telefone,
    formatar_cep,
    validar_email,
    somente_numeros,
)
from .models import ChamadoSuporte, MensagemSuporte

from django.shortcuts import redirect
from configuracoes.models import PreferenciasUsuario
from django.urls import reverse, NoReverseMatch
from produtos.models import HistoricoProduto


def _localizar_sqlite(pasta):
    for raiz, _, arquivos in os.walk(pasta):
        for nome in arquivos:
            if nome.lower().endswith((".db", ".sqlite", ".sqlite3")):
                return os.path.join(raiz, nome)
    return None


logger = logging.getLogger(__name__)

LIMITE_IMAGEM_BYTES = 30 * 1024 * 1024   # 30 MB
LIMITE_VIDEO_BYTES = 50 * 1024 * 1024    # 50 MB
LIMITE_ARQUIVO_BYTES = 25 * 1024 * 1024  # 25 MB

EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
EXTENSOES_VIDEO = {".mp4", ".mov", ".webm", ".mkv", ".avi"}
EXTENSOES_ARQUIVO = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv",
    ".txt", ".ppt", ".pptx", ".zip", ".rar", ".7z", ".json", ".xml"
}

CABECALHOS_USUARIOS = [
    "Nome",
    "Usuário",
    "Senha",
    "Confirmar Senha",
    "CEP",
    "Endereço",
    "Número",
    "Cidade",
    "Bairro",
    "Estado",
    "Complemento",
    "Telefone",
    "E-mail",
    "Data de Nascimento",
    "RG",
    "CPF",
    "CNPJ",
]


def _classificar_midia(nome_arquivo: str, content_type: str = ""):
    ext = os.path.splitext(nome_arquivo or "")[1].lower()
    ctype = (content_type or "").lower()

    if ctype.startswith("image/") or ext in EXTENSOES_IMAGEM:
        return "imagem", ext or ".png", LIMITE_IMAGEM_BYTES
    if ctype.startswith("video/") or ext in EXTENSOES_VIDEO:
        return "video", ext or ".mp4", LIMITE_VIDEO_BYTES
    return "arquivo", ext or ".bin", LIMITE_ARQUIVO_BYTES


def _escapar_html_tg(valor: str) -> str:
    return html.escape(valor or "", quote=False)

def _limpar_markdown_tg(texto: str) -> str:
    # Remove negrito/itálico simples em markdown para não poluir o texto no Telegram
    limpo = re.sub(r"\*\*(.*?)\*\*", r"\1", texto or "")
    limpo = re.sub(r"__(.*?)__", r"\1", limpo)
    # Normaliza espaços extras mantendo quebras de linha
    limpo = re.sub(r"[ \t]+\n", "\n", limpo)
    limpo = re.sub(r"\n{3,}", "\n\n", limpo)
    return limpo.strip()


def _montar_bloco_historico_tg(historico_lista: list) -> str:
    if not isinstance(historico_lista, list) or not historico_lista:
        return ""

    itens_validos = []
    for item in historico_lista[-10:]:
        if not isinstance(item, dict):
            continue
        tipo = item.get("tipo")
        texto = _limpar_markdown_tg(str(item.get("texto") or ""))
        if tipo not in ("usuario", "ia") or not texto:
            continue
        if len(texto) > 1200:
            texto = texto[:1197].rstrip() + "..."
        itens_validos.append((tipo, texto))

    if not itens_validos:
        return ""

    blocos_turnos = []
    for tipo, texto in itens_validos:
        rotulo = "👤 <b>Usuário:</b>" if tipo == "usuario" else "🤖 <b>IA:</b>"
        texto_seguro = _escapar_html_tg(texto)
        blocos_turnos.append(f"{rotulo}\n{texto_seguro}")

    cabecalho_hist = (
        "\n\n"
        + "─" * 20
        + f"\n📜 <b>Histórico da conversa ({len(itens_validos)} msgs)</b>\n"
        + "─" * 20
        + "\n\n"
    )

    return cabecalho_hist + "\n\n".join(blocos_turnos)


def moeda_para_decimal(valor):
    if not valor:
        return Decimal("0")

    valor = (valor.replace("R$", "").replace(".", "").replace(",", ".").strip())

    return Decimal(valor)


def porcentagem_para_decimal(valor):
    if not valor:
        return Decimal("0")

    valor = valor.replace("%", "").strip()

    return Decimal(valor)


@login_required
def dashboard(request):
    return render(request, 'dashboard.html')


@login_required
def estoque(request):

    produtos = Produto.objects.all().order_by("-data_cadastro")

    preferencias, _ = PreferenciasUsuario.objects.get_or_create(
        usuario=request.user
    )

    return render(request, "estoque.html", {
        "produtos": produtos,
        "saidas": [],
        "preferencias": preferencias,
    })


@login_required
def usuarios(request):

    usuarios_ativos = User.objects.filter(is_active=True)
    usuarios_inativos = User.objects.filter(is_active=False)

    preferencias, _ = PreferenciasUsuario.objects.get_or_create(
        usuario=request.user
    )

    return render(request, 'usuarios.html',
                  {'usuarios': usuarios_ativos,
                   'usuarios_inativos': usuarios_inativos,
                   "preferencias": preferencias,

                   })


@login_required
def cadastrar_produtos(request):
    if request.method == "POST":
        try:
            cliente_id = request.POST.get("cliente")
            if not cliente_id:
                return JsonResponse({
                    "status": "erro",
                    "mensagem": "Selecione um cliente para vincular o produto"
                }, status=400)

            cliente_obj = get_object_or_404(Cliente, id=cliente_id)

            quantidade = int(request.POST.get("quantidade"))
            valor_unitario = moeda_para_decimal(request.POST.get("valor_unitario"))
            desconto = porcentagem_para_decimal(request.POST.get("desconto"))

            CENTAVOS = Decimal("0.01")

            total_sem_desconto = (
                Decimal(quantidade) * valor_unitario
            ).quantize(CENTAVOS, rounding=ROUND_HALF_UP)

            valor_desconto = (
                total_sem_desconto * desconto / Decimal("100")
            ).quantize(CENTAVOS, rounding=ROUND_HALF_UP)

            total_com_desconto = (
                total_sem_desconto - valor_desconto
            ).quantize(CENTAVOS, rounding=ROUND_HALF_UP)

            produto = Produto.objects.create(
                nome=request.POST.get("nome"),
                codigo=request.POST.get("codigo"),
                descricao=request.POST.get("descricao"),
                cliente=cliente_obj,
                quantidade=quantidade,
                valor_unitario=valor_unitario,
                desconto=desconto,
                valor_total=total_com_desconto,
                total_sem_desconto=total_sem_desconto,
                total_com_desconto=total_com_desconto,
                data_cadastro=request.POST.get("data_cadastro"),
                imagem=request.FILES.get("imagem"),
                criado_por=request.user,
                status_saida=0
            )

            # Resposta JSON tratada
            return JsonResponse({
                "status": "ok",
                "mensagem": "Produto cadastrado com sucesso!"
            })

        except Exception as e:
            return JsonResponse({
                "status": "erro",
                "mensagem": f"Erro ao cadastrar produto: {str(e)}"
            }, status=400)

    produtos = (
        Produto.objects
        .select_related("cliente", "criado_por")
        .order_by("-id")
    )
    clientes = Cliente.objects.only(
        "id", "nome"
    ).order_by("nome")

    return render(
        request,
        "produtos.html",
        {
            "produtos": produtos,
            "clientes": clientes
        }
    )


# LEVA ATÉ A PÁGINA DE CADASTRAR USUÁRIOS
@login_required
def cadastrar_usuarios(request):
    usuarios = User.objects.select_related("perfil").all().order_by("-date_joined")

    return render(
        request,
        "cadastrar_usuarios.html",
        {
            "usuarios": usuarios,
            "usuario_atual_id": request.user.id,
        }
    )


@login_required
def clientes(request):
    clientes_juridicos = Cliente.objects.filter(tipo_cliente="juridico").order_by("-data_inclusao")
    clientes_fisicos = Cliente.objects.filter(tipo_cliente="fisico").order_by("-data_inclusao")

    return render(
        request,
        "clientes.html",
        {
            "clientes_juridicos": clientes_juridicos,
            "clientes_fisicos": clientes_fisicos,
        }
    )


@login_required
def apagar_produto(request, id):

    if request.method != "POST":
        return JsonResponse({
            "status": "erro",
            "mensagem": "Método inválido."
        })

    try:
        with transaction.atomic():

            produto = Produto.objects.select_for_update().get(id=id)

            # Remove todos os históricos vinculados ao produto
            HistoricoProduto.objects.filter(
                produto=produto
            ).delete()

            # Exclui o produto
            produto.delete()

        return JsonResponse({
            "status": "ok",
            "mensagem": "Produto e histórico excluídos com sucesso."
        })

    except Produto.DoesNotExist:

        return JsonResponse({
            "status": "erro",
            "mensagem": "Produto não encontrado."
        })


@login_required
def atualizar_produto(request, id):

    if request.method != "POST":
        return JsonResponse({
            "status": "erro",
            "mensagem": "Método inválido."
        })

    try:

        produto = Produto.objects.get(id=id)

        quantidade = int(request.POST.get("quantidade"))

        valor_unitario = moeda_para_decimal(
            request.POST.get("valor_unitario")
        )

        desconto = porcentagem_para_decimal(
            request.POST.get("desconto")
        )

        total_sem_desconto = quantidade * valor_unitario

        valor_desconto = total_sem_desconto * (desconto / Decimal("100"))

        total_com_desconto = total_sem_desconto - valor_desconto

        produto.nome = request.POST.get("nome")
        produto.descricao = request.POST.get("descricao")
        produto.quantidade = quantidade
        produto.valor_unitario = valor_unitario
        produto.desconto = desconto
        produto.total_sem_desconto = total_sem_desconto
        produto.total_com_desconto = total_com_desconto
        produto.valor_total = total_com_desconto
        produto.data_cadastro = request.POST.get("data_cadastro")

        if request.FILES.get("imagem"):
            produto.imagem = request.FILES.get("imagem")

        produto.save()

        return JsonResponse({
            "status": "ok"
        })

    except Produto.DoesNotExist:

        return JsonResponse({
            "status": "erro",
            "mensagem": "Produto não encontrado."
        })


@login_required
def atualizar_tabela_produtos(request):

    produtos = Produto.objects.select_related("criado_por").all()

    # ============================
    # FILTRO
    # ============================
    tipo = request.GET.get("tipo")
    valor = request.GET.get("valor")

    if tipo and valor:

        if tipo == "nome":
            produtos = produtos.filter(
                nome__icontains=valor
            )

        elif tipo == "cliente":
            produtos = produtos.filter(
                cliente__icontains=valor
            )

        elif tipo == "codigo":
            produtos = produtos.filter(
                codigo__icontains=valor
            )

        elif tipo == "criado_por":
            produtos = produtos.filter(
                criado_por__username__icontains=valor
            )

        elif tipo == "data_cadastro":
            produtos = produtos.filter(
                data_cadastro=valor
            )

    # ============================
    # ORDENAÇÃO
    # ============================
    ordem = request.GET.get("ordem")

    if ordem == "asc":
        produtos = produtos.order_by("nome")

    elif ordem == "desc":
        produtos = produtos.order_by("-nome")

    else:
        produtos = produtos.order_by("-id")

    return render(
        request,
        "tabela_body.html",
        {
            "produtos": produtos
        }
    )


@login_required
def duplicar_produto(request, id):
    if request.method == "POST":
        produto_original = get_object_or_404(Produto, id=id)

        novo_codigo = f"PRD-{random.randint(100000, 999999)}"

        while Produto.objects.filter(codigo=novo_codigo).exists():
            novo_codigo = f"PRD-{random.randint(100000, 999999)}"

        # Cria uma nova instância copiando os dados do original
        novo_produto = Produto.objects.create(
            nome=f"{produto_original.nome} (Cópia)",
            codigo=novo_codigo,
            descricao=produto_original.descricao,
            cliente=produto_original.cliente,
            quantidade=produto_original.quantidade,
            valor_unitario=produto_original.valor_unitario,
            desconto=produto_original.desconto,
            total_sem_desconto=produto_original.total_sem_desconto,
            total_com_desconto=produto_original.total_com_desconto,
            valor_total=produto_original.valor_total,
            imagem=produto_original.imagem,  # Copia a referência da imagem
            data_cadastro=produto_original.data_cadastro,
            criado_por=request.user,
            status_saida=produto_original.status_saida
        )
        return JsonResponse({
            "status": "ok",
            "mensagem": f"Produto duplicado com sucesso! Novo ID: {novo_produto.id}"
        })

    return JsonResponse({"status": "erro", "mensagem": "Método inválido."}, status=400)


@login_required
def obter_usuario(request, usuario_id):
    try:
        usuario = get_object_or_404(
            User.objects.select_related("perfil"),
            id=usuario_id
        )

        eh_superusuario = request.user.is_superuser
        eh_administrador = usuario_eh_administrador(request.user)

        if usuario.is_superuser and not eh_superusuario:
            return JsonResponse({
                "sucesso": False,
                "mensagem": (
                    "Você não tem permissão para acessar "
                    "ou gerenciar contas de Superusuário."
                )
            }, status=403)

        if not eh_administrador and request.user.id != usuario.id:
            return JsonResponse({
                "sucesso": False,
                "mensagem": "Você não tem permissão para acessar este usuário."
            }, status=403)

        perfil = getattr(usuario, "perfil", None)

        foto_url = ""

        if perfil and perfil.imagem:
            try:
                foto_url = perfil.imagem.url
            except ValueError:
                pass

        acesso_atual = (
            getattr(perfil, "acesso", "") or ""
        ).strip()

        if usuario.is_superuser:
            acesso_atual = "Superusuário"

        elif acesso_atual.casefold() in ("", "usuário", "usuario"):
            acesso_atual = "Usuário"

        elif acesso_atual.casefold() == "superusuario":
            acesso_atual = "Superusuário"

        return JsonResponse({
            "sucesso": True,
            "usuario": {
                "id": usuario.id,
                "nome": usuario.get_full_name() or usuario.username,
                "username": usuario.username,
                "email": usuario.email,
                "cep": getattr(perfil, "cep", "") or "",
                "endereco": getattr(perfil, "endereco", "") or "",
                "numero": getattr(perfil, "numero", "") or "",
                "bairro": getattr(perfil, "bairro", "") or "",
                "cidade": getattr(perfil, "cidade", "") or "",
                "estado": getattr(perfil, "estado", "") or "",
                "complemento": getattr(perfil, "complemento", "") or "",
                "telefone": getattr(perfil, "telefone", "") or "",
                "data_nascimento": (
                    perfil.data_nascimento.strftime("%Y-%m-%d")
                    if perfil and perfil.data_nascimento
                    else ""
                ),
                "rg": getattr(perfil, "rg", "") or "",
                "cpf": getattr(perfil, "cpf", "") or "",
                "cnpj": getattr(perfil, "cnpj", "") or "",
                "perfil": acesso_atual,
                "acesso": acesso_atual,
                "imagem": foto_url,
                "foto_url": foto_url,
            }
        })

    except User.DoesNotExist:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Usuário não encontrado."
        }, status=404)


@login_required
@require_POST
def atualizar_usuario(request, usuario_id):
    try:
        with transaction.atomic():

            usuario = get_object_or_404(
                User.objects.select_for_update(),
                id=usuario_id
            )

            solicitante = request.user
            eh_superusuario = solicitante.is_superuser
            eh_administrador = usuario_eh_administrador(solicitante)
            eh_proprio_usuario = solicitante.id == usuario.id

            # Não permite que Administradores gerenciem Superusuários.
            if usuario.is_superuser and not eh_superusuario:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Você não tem permissão para alterar "
                        "contas de Superusuário."
                    )
                }, status=403)

            # Somente Administrador ou o próprio usuário pode editar.
            if not (eh_administrador or eh_proprio_usuario):
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Você não tem permissão para editar este usuário."
                    )
                }, status=403)

            perfil, _ = PerfilUsuario.objects.get_or_create(
                usuario=usuario
            )

            acesso_solicitado = request.POST.get(
                "acesso",
                perfil.acesso
            ).strip()

            acesso_atual = (
                "Superusuário"
                if usuario.is_superuser
                else (perfil.acesso or "Usuário").strip()
            )

            alterou_acesso = (
                acesso_solicitado.casefold()
                != acesso_atual.casefold()
            )

            # Impede alteração do próprio nível de acesso.
            if eh_proprio_usuario and alterou_acesso:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Você não pode alterar o próprio perfil de acesso."
                    )
                }, status=403)

            # Somente Administrador ou Superusuário altera perfis.
            if alterou_acesso and not eh_administrador:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Você não tem permissão para alterar "
                        "o perfil de acesso deste usuário."
                    )
                }, status=403)

            # Aplica as regras de promoção e rebaixamento.
            if alterou_acesso:
                aplicar_nivel_acesso(
                    usuario,
                    perfil,
                    acesso_solicitado,
                    solicitante_superuser=eh_superusuario
                )

            # Dados do usuário.
            usuario.first_name = request.POST.get("nome", "").strip()
            usuario.username = request.POST.get("username", "").strip()
            usuario.email = request.POST.get("email", "").strip()

            senha = request.POST.get("senha", "").strip()

            if senha:
                usuario.set_password(senha)

            usuario.save()

            # Dados do perfil.
            perfil.cep = request.POST.get("cep", "").strip()
            perfil.endereco = request.POST.get("endereco", "").strip()
            perfil.numero = request.POST.get("numero", "").strip()
            perfil.cidade = request.POST.get("cidade", "").strip()
            perfil.bairro = request.POST.get("bairro", "").strip()
            perfil.estado = request.POST.get("estado", "").strip()
            perfil.complemento = request.POST.get("complemento", "").strip()
            perfil.telefone = request.POST.get("telefone", "").strip()
            perfil.rg = request.POST.get("rg", "").strip()
            perfil.cpf = request.POST.get("cpf", "").strip()
            perfil.cnpj = request.POST.get("cnpj", "").strip()

            data_nascimento = request.POST.get(
                "data_nascimento", ""
            ).strip()

            if data_nascimento:
                try:
                    perfil.data_nascimento = datetime.strptime(
                        data_nascimento,
                        "%Y-%m-%d"
                    ).date()
                except ValueError:
                    return JsonResponse({
                        "sucesso": False,
                        "mensagem": "Data de nascimento inválida."
                    }, status=400)
            else:
                perfil.data_nascimento = None

            if request.FILES.get("imagem"):
                perfil.imagem = request.FILES.get("imagem")

            perfil.save()

        return JsonResponse({
            "sucesso": True,
            "mensagem": "Usuário atualizado com sucesso!"
        })

    except PermissionError as erro:
        return JsonResponse({
            "sucesso": False,
            "mensagem": str(erro)
        }, status=403)

    except ValueError as erro:
        return JsonResponse({
            "sucesso": False,
            "mensagem": str(erro)
        }, status=400)

    except Exception as erro:
        logger.exception("Erro ao atualizar usuário")

        return JsonResponse({
            "sucesso": False,
            "mensagem": "Erro interno ao atualizar usuário."
        }, status=500)


@login_required
def cadastrar_usuario(request):

    if request.method != "POST":
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Método inválido."
        }, status=405)

    try:

        # =========================================
        # DADOS DO USUÁRIO
        # =========================================

        nome = request.POST.get("nome", "").strip()
        username = request.POST.get("username", "").strip()
        senha = request.POST.get("senha", "").strip()
        email = request.POST.get("email", "").strip()

        # =========================================
        # VALIDAÇÕES
        # =========================================

        if not nome:
            return JsonResponse({
                "sucesso": False,
                "campo": "nome",
                "mensagem": "Informe o nome do usuário."
            }, status=400)

        if not username:
            return JsonResponse({
                "sucesso": False,
                "campo": "username",
                "mensagem": "Informe o nome de usuário."
            }, status=400)

        if not senha:
            return JsonResponse({
                "sucesso": False,
                "campo": "senha",
                "mensagem": "Informe a senha."
            }, status=400)

        if not email:
            return JsonResponse({
                "sucesso": False,
                "campo": "email",
                "mensagem": "Informe o e-mail."
            }, status=400)

        # =========================================
        # VERIFICA SE USERNAME JÁ EXISTE
        # =========================================

        if User.objects.filter(username=username).exists():

            return JsonResponse({
                "sucesso": False,
                "campo": "username",
                "mensagem": "Este nome de usuário já está cadastrado."
            }, status=400)

        # =========================================
        # VERIFICA SE E-MAIL JÁ EXISTE
        # =========================================

        if User.objects.filter(email=email).exists():

            return JsonResponse({
                "sucesso": False,
                "campo": "email",
                "mensagem": "Este e-mail já está cadastrado."
            }, status=400)

        # =========================================
        # AUTORIZAÇÃO DO PERFIL DE ACESSO
        # =========================================

        acesso = request.POST.get(
            "acesso",
            "Usuário"
        ).strip()

        eh_superusuario = request.user.is_superuser
        eh_administrador = usuario_eh_administrador(request.user)

        if acesso.casefold() in ("superusuário", "superusuario"):
            if not eh_superusuario:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Somente um Superusuário pode cadastrar "
                        "outro Superusuário."
                    )
                }, status=403)

        elif acesso.casefold() == "administrador":
            if not eh_administrador:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Você não tem permissão para cadastrar "
                        "um Administrador."
                    )
                }, status=403)

        elif not eh_administrador:
            if acesso.casefold() not in (
                "usuário",
                "usuario",
                "usuário",
                "usuario"
            ):
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Você não tem permissão para cadastrar "
                        "usuários com esse perfil."
                    )
                }, status=403)

        # =========================================
        # CRIA O USER
        # =========================================

        usuario = User.objects.create_user(
            username=username,
            email=email,
            password=senha
        )

        usuario.first_name = nome

        usuario.save()

        # =========================================
        # PERFIL
        # =========================================

        perfil = usuario.perfil

        perfil.cep = request.POST.get("cep", "").strip()
        perfil.endereco = request.POST.get("endereco", "").strip()
        perfil.numero = request.POST.get("numero", "").strip()
        perfil.cidade = request.POST.get("cidade", "").strip()
        perfil.bairro = request.POST.get("bairro", "").strip()
        perfil.estado = request.POST.get("estado", "").strip()
        perfil.complemento = request.POST.get("complemento", "").strip()
        perfil.telefone = request.POST.get("telefone", "").strip()

        perfil.rg = request.POST.get("rg", "").strip()
        perfil.cpf = request.POST.get("cpf", "").strip()
        perfil.cnpj = request.POST.get("cnpj", "").strip()

        # =========================================
        # DATA DE NASCIMENTO
        # =========================================

        data_nascimento = request.POST.get(
            "data_nascimento",
            ""
        ).strip()

        if data_nascimento:

            from datetime import datetime

            perfil.data_nascimento = datetime.strptime(
                data_nascimento,
                "%Y-%m-%d"
            ).date()

        else:

            perfil.data_nascimento = None

        # =========================================
        # ACESSO
        # =========================================

        acesso = request.POST.get(
            "acesso",
            ""
        ).strip()

        if acesso:
            perfil.acesso = acesso
        else:
            perfil.acesso = "Usuário"

        # =========================================
        # FOTO
        # =========================================

        if request.FILES.get("imagem"):
            perfil.imagem = request.FILES.get("imagem")

        # =========================================
        # SALVA PERFIL
        # =========================================

        perfil.save()

        # =========================================
        # RESPOSTA
        # =========================================

        return JsonResponse({
            "sucesso": True,
            "mensagem": "Usuário cadastrado com sucesso!",
            "usuario_id": usuario.id
        })

    except Exception as e:

        return JsonResponse({
            "sucesso": False,
            "mensagem": f"Erro ao cadastrar usuário: {str(e)}"
        }, status=400)


@login_required
def verificar_username(request):
    username = request.GET.get('username', '').strip()
    usuario_id = request.GET.get('usuario_id', '').strip()

    if not username:
        return JsonResponse({'existe': False})

    # Consulta se o nome de usuário já existe no banco
    query = User.objects.filter(username__iexact=username)

    # Se estiver editando um usuário existente, ignora o próprio ID
    if usuario_id and usuario_id.isdigit():
        query = query.exclude(id=int(usuario_id))

    existe = query.exists()

    return JsonResponse({'existe': existe})


@login_required
def atualizar_tabela_usuarios(request):
    try:
        usuarios = User.objects.select_related("perfil").all().order_by("-date_joined")

        # Filtros
        tipo = request.GET.get("tipo")
        valor = request.GET.get("valor", "").strip()

        if tipo and valor:
            if tipo == "nome":
                usuarios = usuarios.filter(first_name__icontains=valor)
            elif tipo == "usuario":
                usuarios = usuarios.filter(username__icontains=valor)
            elif tipo == "email":
                usuarios = usuarios.filter(email__icontains=valor)
            elif tipo == "telefone":
                usuarios = usuarios.filter(perfil__telefone__icontains=valor)
            elif tipo == "rg":
                usuarios = usuarios.filter(perfil__rg__icontains=valor)
            elif tipo == "cpf":
                usuarios = usuarios.filter(perfil__cpf__icontains=valor)
            elif tipo == "cnpj":
                usuarios = usuarios.filter(perfil__cnpj__icontains=valor)
            elif tipo == "acesso":
                usuarios = usuarios.filter(perfil__acesso__icontains=valor)

        ordem = request.GET.get("ordem")
        if ordem == "asc":
            usuarios = usuarios.order_by("first_name", "username")
        elif ordem == "desc":
            usuarios = usuarios.order_by("-first_name", "-username")

        contexto = {
            "usuarios": usuarios,
            "usuario_atual_id": request.user.id,
        }

        # Verifique se o caminho do seu template está correto
        html = render_to_string("cadastrar_usuarios/tabela_usuarios.html", contexto, request=request)

        return JsonResponse({
            "sucesso": True,
            "html": html
        })

    except Exception as e:
        print(f"Erro ao atualizar tabela de usuários: {e}")
        return JsonResponse({
            "sucesso": False,
            "mensagem": f"Erro ao renderizar tabela: {str(e)}"
        }, status=500)


@login_required
@require_POST
def apagar_usuario(request, usuario_id):
    if request.user.id == usuario_id:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Você não pode apagar o próprio usuário enquanto estiver logado."
        }, status=400)

    try:
        with transaction.atomic():
            usuario = get_object_or_404(
                User.objects.select_for_update(),
                id=usuario_id
            )

            eh_superusuario = request.user.is_superuser
            eh_administrador = usuario_eh_administrador(request.user)

            if not eh_administrador:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": "Você não tem permissão para excluir usuários."
                }, status=403)

            if usuario.is_superuser and not eh_superusuario:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": "Você não tem permissão para excluir contas de Superusuário."
                }, status=403)

            usuario.delete()

        return JsonResponse({
            "sucesso": True,
            "mensagem": "Usuário removido com sucesso."
        })

    except Exception:
        logger.exception("Erro ao apagar usuário")

        return JsonResponse({
            "sucesso": False,
            "mensagem": "Erro interno ao apagar usuário."
        }, status=500)


@login_required
@require_POST
def cadastrar_cliente(request):
    try:
        tipo_cliente = request.POST.get("tipo_cliente", "").strip()

        # Identificação e Documentos
        nome = request.POST.get("nome", "").strip()
        razao_social = request.POST.get("razao_social", "").strip()
        cnpj = request.POST.get("cnpj", "").strip()
        rg = request.POST.get("rg", "").strip()
        cpf = request.POST.get("cpf", "").strip()
        email = request.POST.get("email", "").strip()

        # CNH
        cnh = request.POST.get("cnh", "").strip() or None
        categoria_cnh = request.POST.get("categoria_cnh", "").strip() or None
        emissao_cnh = request.POST.get("emissao_cnh", "").strip() or None
        vencimento_cnh = request.POST.get("vencimento_cnh", "").strip() or None

        # Contato e Endereço
        telefone = request.POST.get("telefone", "").strip()
        cep = request.POST.get("cep", "").strip()
        endereco = request.POST.get("endereco", "").strip()
        numero = request.POST.get("numero", "").strip()
        cidade = request.POST.get("cidade", "").strip()
        bairro = request.POST.get("bairro", "").strip()
        estado = request.POST.get("estado", "").strip()
        complemento = request.POST.get("complemento", "").strip() or None

        # Controle
        status = request.POST.get("status", "").strip()
        categoria = request.POST.get("categoria", "").strip()

        if tipo_cliente not in ["juridico", "fisico"]:
            return JsonResponse({
                "sucesso": False,
                "mensagem": "Selecione um tipo de cliente válido (Físico ou Jurídico)."
            }, status=400)

        if tipo_cliente == "juridico":
            if not all([nome, razao_social, cnpj, rg, cpf, email]):
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": "Para Cliente Jurídico, os campos Nome, Razão Social, CNPJ, RG, CPF e E-mail são obrigatórios."
                }, status=400)
        else:
            cnpj = None
            razao_social = None
            if not all([nome, rg, cpf, email]):
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": "Para Cliente Físico, os campos Nome, RG, CPF e E-mail são obrigatórios."
                }, status=400)

        if not telefone:
            return JsonResponse({"sucesso": False, "mensagem": "O campo Telefone é obrigatório."}, status=400)

        if not all([cep, endereco, numero, cidade, bairro, estado]):
            return JsonResponse({
                "sucesso": False,
                "mensagem": "Todos os campos de endereço são obrigatórios."
            }, status=400)

        if not status:
            return JsonResponse({"sucesso": False, "mensagem": "O campo Status é obrigatório."}, status=400)

        if not categoria:
            return JsonResponse({"sucesso": False, "mensagem": "O campo Categoria do Cliente é obrigatório."}, status=400)

        campos_cnh = [cnh, categoria_cnh, emissao_cnh, vencimento_cnh]
        if any(campos_cnh) and not all(campos_cnh):
            return JsonResponse({
                "sucesso": False,
                "mensagem": "Ao preencher qualquer dado da CNH, todos os campos referentes a ela tornam-se obrigatórios."
            }, status=400)

        cliente = Cliente.objects.create(
            tipo_cliente=tipo_cliente,
            nome=nome,
            razao_social=razao_social,
            cnpj=cnpj,
            rg=rg,
            cpf=cpf,
            email=email,
            cnh=cnh,
            categoria_cnh=categoria_cnh,
            emissao_cnh=emissao_cnh,
            vencimento_cnh=vencimento_cnh,
            telefone=telefone,
            cep=cep,
            endereco=endereco,
            numero=numero,
            complemento=complemento,
            cidade=cidade,
            bairro=bairro,
            estado=estado,
            status=status,
            categoria=categoria,
            modo_valor_gasto="Automático (somar produtos)"
        )

        ClienteHistorico.objects.create(
            cliente=cliente,
            usuario=request.user,
            nome_cliente=cliente.nome,
            tipo_cliente=cliente.tipo_cliente,
            acao="Cadastro",
            descricao=(
                f"Cliente {cliente.nome} "
                f"cadastrado no sistema."
            )
        )

        # CONVERSÃO PARA HORÁRIO LOCAL COM timezone.localtime
        data_inclusao_fmt = timezone.localtime(cliente.data_inclusao).strftime("%d/%m/%Y %H:%M") if cliente.data_inclusao else "-"
        data_atualizacao_fmt = timezone.localtime(cliente.ultima_atualizacao).strftime("%d/%m/%Y %H:%M") if cliente.ultima_atualizacao else "-"

        emissao_cnh_fmt = cliente.emissao_cnh.strftime("%d/%m/%Y") if cliente.emissao_cnh else "-"
        vencimento_cnh_fmt = cliente.vencimento_cnh.strftime("%d/%m/%Y") if cliente.vencimento_cnh else "-"
        emissao_cnh_raw = cliente.emissao_cnh.strftime("%Y-%m-%d") if cliente.emissao_cnh else ""
        vencimento_cnh_raw = cliente.vencimento_cnh.strftime("%Y-%m-%d") if cliente.vencimento_cnh else ""

        return JsonResponse({
            "sucesso": True,
            "mensagem": "Cliente cadastrado com sucesso!",
            "cliente": {
                "id": cliente.id,
                "tipo": cliente.tipo_cliente,
                "nome": cliente.nome,
                "razao": cliente.razao_social or "-",
                "data_inclusao": data_inclusao_fmt,
                "cnpj": cliente.cnpj or "-",
                "rg": cliente.rg or "-",
                "cpf": cliente.cpf or "-",
                "email": cliente.email or "-",
                "telefone": cliente.telefone or "-",
                "cnh": cliente.cnh or "-",
                "categoria_cnh": cliente.categoria_cnh or "-",
                "emissao_cnh": emissao_cnh_fmt,
                "vencimento_cnh": vencimento_cnh_fmt,
                "emissao_cnh_raw": emissao_cnh_raw,
                "vencimento_cnh_raw": vencimento_cnh_raw,
                "cep": cliente.cep or "-",
                "estado": cliente.estado or "-",
                "endereco": cliente.endereco or "-",
                "numero": cliente.numero or "-",
                "complemento": cliente.complemento or "-",
                "cidade": cliente.cidade or "-",
                "bairro": cliente.bairro or "-",
                "status": cliente.status,
                "categoria": cliente.categoria or "-",
                "ultima_atualizacao": data_atualizacao_fmt,
                "valor_gasto": "0,00",
                "modo_valor_gasto": cliente.modo_valor_gasto,
                "ultima_compra": "-"
            }
        })

    except Exception as erro:
        print(f"Erro ao cadastrar cliente: {erro}")
        return JsonResponse({
            "sucesso": False,
            "mensagem": f"Erro interno ao cadastrar cliente: {str(erro)}"
        }, status=500)


@login_required
@require_POST
def editar_cliente(request, cliente_id):
    try:
        cliente = get_object_or_404(Cliente, id=cliente_id)

        # Guarda os dados originais antes da edição
        dados_originais = {
            "tipo_cliente": cliente.tipo_cliente,
            "nome": cliente.nome,
            "razao_social": cliente.razao_social,
            "cnpj": cliente.cnpj,
            "rg": cliente.rg,
            "cpf": cliente.cpf,
            "email": cliente.email,
            "telefone": cliente.telefone,
            "cnh": cliente.cnh,
            "categoria_cnh": cliente.categoria_cnh,
            "emissao_cnh": cliente.emissao_cnh,
            "vencimento_cnh": cliente.vencimento_cnh,
            "cep": cliente.cep,
            "estado": cliente.estado,
            "endereco": cliente.endereco,
            "numero": cliente.numero,
            "complemento": cliente.complemento,
            "cidade": cliente.cidade,
            "bairro": cliente.bairro,
            "status": cliente.status,
            "categoria": cliente.categoria,
            "modo_valor_gasto": cliente.modo_valor_gasto,
            "valor_gasto": cliente.valor_gasto,
            "ultima_atualizacao": cliente.ultima_atualizacao,
            "ultima_compra": cliente.ultima_compra,
        }

        tipo_cliente = request.POST.get("tipo_cliente", "").strip()

        # =========================================================
        # 1. CAPTURA DOS CAMPOS SENSÍVEIS (NORMALIZADOS)
        # =========================================================

        # 1. Modo do Valor Gasto
        modo_post = request.POST.get("modo_valor_gasto", "").strip()
        modo_original = cliente.modo_valor_gasto or "Automático (somar produtos)"
        alterou_modo = bool(modo_post and modo_post != modo_original)

        # 2. Valor Gasto Total
        valor_raw = (
            request.POST.get("valor_gasto", "")
            .replace("R$", "")
            .replace(".", "")
            .replace(",", ".")
            .strip()
        )

        alterou_valor = False
        novo_valor_gasto = cliente.valor_gasto

        if valor_raw:
            try:
                valor_convertido = Decimal(valor_raw)

                if abs(valor_convertido - cliente.valor_gasto) > Decimal("0.001"):
                    alterou_valor = True
                    novo_valor_gasto = valor_convertido

            except Exception:
                pass

        # 3. Datas Sensíveis
        data_atualizacao_original_str = (
            timezone.localtime(cliente.ultima_atualizacao).strftime("%d/%m/%Y %H:%M")
            if cliente.ultima_atualizacao
            else "-"
        )

        data_compra_original_str = (
            timezone.localtime(cliente.ultima_compra).strftime("%d/%m/%Y %H:%M")
            if cliente.ultima_compra
            else "-"
        )

        data_atualizacao_post = request.POST.get(
            "ultima_atualizacao",
            ""
        ).strip()

        data_compra_post = request.POST.get(
            "ultima_compra",
            ""
        ).strip()

        alterou_data_atualizacao = bool(
            data_atualizacao_post
            and data_atualizacao_post != data_atualizacao_original_str
        )

        alterou_data_compra = bool(
            data_compra_post
            and data_compra_post != data_compra_original_str
        )

        # =========================================================
        # 2. CHECK SE REALMENTE ALTEROU ALGUM DOS 4 SENSÍVEIS
        # =========================================================

        alterou_dados_sensiveis = (
            alterou_modo
            or alterou_valor
            or alterou_data_atualizacao
            or alterou_data_compra
        )

        # =========================================================
        # 3. VALIDAÇÃO DE SENHA
        # =========================================================

        if alterou_dados_sensiveis:

            senha_confirmacao = request.POST.get(
                "senha_confirmacao",
                ""
            ).strip()

            if not senha_confirmacao:
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Campos de dados sensíveis foram alterados. "
                        "Por favor, informe sua senha para prosseguir."
                    )
                }, status=400)

            if not request.user.check_password(senha_confirmacao):
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": (
                        "Senha incorreta. "
                        "A alteração de dados sensíveis foi bloqueada."
                    )
                }, status=403)

        # =========================================================
        # 4. ATUALIZAÇÃO DOS CAMPOS NORMAIS
        # =========================================================

        cliente.tipo_cliente = tipo_cliente
        cliente.nome = request.POST.get("nome", "").strip()
        cliente.razao_social = (
            request.POST.get("razao_social", "").strip()
            or None
        )

        cliente.cnpj = (
            request.POST.get("cnpj", "").strip() or None
            if tipo_cliente == "juridico"
            else None
        )

        cliente.rg = request.POST.get("rg", "").strip() or None
        cliente.cpf = request.POST.get("cpf", "").strip() or None
        cliente.email = request.POST.get("email", "").strip() or None
        cliente.telefone = request.POST.get("telefone", "").strip()

        cliente.cnh = request.POST.get("cnh", "").strip() or None

        cliente.categoria_cnh = (
            request.POST.get("categoria_cnh", "").strip()
            or None
        )

        cliente.emissao_cnh = (
            request.POST.get("emissao_cnh", "").strip()
            or None
        )

        cliente.vencimento_cnh = (
            request.POST.get("vencimento_cnh", "").strip()
            or None
        )

        cliente.cep = request.POST.get("cep", "").strip()
        cliente.estado = request.POST.get("estado", "").strip()
        cliente.endereco = request.POST.get("endereco", "").strip()
        cliente.numero = request.POST.get("numero", "").strip()

        cliente.complemento = (
            request.POST.get("complemento", "").strip()
            or None
        )

        cliente.cidade = request.POST.get("cidade", "").strip()
        cliente.bairro = request.POST.get("bairro", "").strip()
        cliente.status = request.POST.get("status", "").strip()
        cliente.categoria = request.POST.get("categoria", "").strip()

        # =========================================================
        # ATUALIZA DADOS SENSÍVEIS
        # =========================================================

        if modo_post:
            cliente.modo_valor_gasto = modo_post

        if alterou_valor:
            cliente.valor_gasto = novo_valor_gasto

        # =========================================================
        # SALVA CLIENTE
        # =========================================================

        cliente.save()

        # Atualização automática do valor gasto
        if cliente.modo_valor_gasto == "Automático (somar produtos)":
            cliente.atualizar_valor_gasto_automatico()

        # Recarrega os dados atualizados do banco
        cliente.refresh_from_db()

        # =========================================================
        # 5. IDENTIFICA OS CAMPOS ALTERADOS
        # =========================================================

        campos_alterados = []

        if dados_originais["tipo_cliente"] != cliente.tipo_cliente:
            campos_alterados.append("Tipo de cliente")

        if dados_originais["nome"] != cliente.nome:
            campos_alterados.append("Nome")

        if dados_originais["razao_social"] != cliente.razao_social:
            campos_alterados.append("Razão Social")

        if dados_originais["cnpj"] != cliente.cnpj:
            campos_alterados.append("CNPJ")

        if dados_originais["rg"] != cliente.rg:
            campos_alterados.append("RG")

        if dados_originais["cpf"] != cliente.cpf:
            campos_alterados.append("CPF")

        if dados_originais["email"] != cliente.email:
            campos_alterados.append("E-mail")

        if dados_originais["telefone"] != cliente.telefone:
            campos_alterados.append("Telefone")

        if dados_originais["cnh"] != cliente.cnh:
            campos_alterados.append("CNH")

        if dados_originais["categoria_cnh"] != cliente.categoria_cnh:
            campos_alterados.append("Categoria da CNH")

        if dados_originais["emissao_cnh"] != cliente.emissao_cnh:
            campos_alterados.append("Emissão da CNH")

        if dados_originais["vencimento_cnh"] != cliente.vencimento_cnh:
            campos_alterados.append("Vencimento da CNH")

        if dados_originais["cep"] != cliente.cep:
            campos_alterados.append("CEP")

        if dados_originais["estado"] != cliente.estado:
            campos_alterados.append("Estado")

        if dados_originais["endereco"] != cliente.endereco:
            campos_alterados.append("Endereço")

        if dados_originais["numero"] != cliente.numero:
            campos_alterados.append("Número")

        if dados_originais["complemento"] != cliente.complemento:
            campos_alterados.append("Complemento")

        if dados_originais["cidade"] != cliente.cidade:
            campos_alterados.append("Cidade")

        if dados_originais["bairro"] != cliente.bairro:
            campos_alterados.append("Bairro")

        if dados_originais["status"] != cliente.status:
            campos_alterados.append("Status")

        if dados_originais["categoria"] != cliente.categoria:
            campos_alterados.append("Categoria")

        if dados_originais["modo_valor_gasto"] != cliente.modo_valor_gasto:
            campos_alterados.append("Modo do valor gasto")

        if dados_originais["valor_gasto"] != cliente.valor_gasto:
            campos_alterados.append("Valor gasto")

        if dados_originais["ultima_atualizacao"] != cliente.ultima_atualizacao:
            campos_alterados.append("Última atualização")

        if dados_originais["ultima_compra"] != cliente.ultima_compra:
            campos_alterados.append("Última compra")

        # =========================================================
        # 6. REGISTRA HISTÓRICO DE EDIÇÃO
        # =========================================================

        if campos_alterados:

            campos_formatados = ", ".join(campos_alterados)

            ClienteHistorico.objects.create(
                cliente=cliente,
                usuario=request.user,
                nome_cliente=cliente.nome,
                tipo_cliente=cliente.tipo_cliente,
                acao="Edição",
                descricao=(
                    f"Cliente {cliente.nome} foi editado no sistema. "
                    f"Campos alterados: {campos_formatados}."
                )
            )

        # =========================================================
        # 7. RETORNO DOS DADOS FORMATADOS
        # =========================================================

        data_inclusao_fmt = (
            timezone.localtime(cliente.data_inclusao).strftime(
                "%d/%m/%Y %H:%M"
            )
            if cliente.data_inclusao
            else "-"
        )

        data_atualizacao_fmt = (
            timezone.localtime(cliente.ultima_atualizacao).strftime(
                "%d/%m/%Y %H:%M"
            )
            if cliente.ultima_atualizacao
            else "-"
        )

        ultima_compra_fmt = (
            timezone.localtime(cliente.ultima_compra).strftime(
                "%d/%m/%Y %H:%M"
            )
            if cliente.ultima_compra
            else "-"
        )

        emissao_cnh_fmt = (
            cliente.emissao_cnh.strftime("%d/%m/%Y")
            if cliente.emissao_cnh
            else "-"
        )

        vencimento_cnh_fmt = (
            cliente.vencimento_cnh.strftime("%d/%m/%Y")
            if cliente.vencimento_cnh
            else "-"
        )

        # Formata com separador de milhar '.' e decimal ','
        valor_gasto_fmt = (
            f"{cliente.valor_gasto:,.2f}"
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

        return JsonResponse({
            "sucesso": True,
            "mensagem": "Cliente atualizado com sucesso!",
            "cliente": {
                "id": cliente.id,
                "tipo": cliente.tipo_cliente,
                "nome": cliente.nome,
                "razao": cliente.razao_social or "-",
                "data_inclusao": data_inclusao_fmt,
                "cnpj": cliente.cnpj or "-",
                "rg": cliente.rg or "-",
                "cpf": cliente.cpf or "-",
                "email": cliente.email or "-",
                "cnh": cliente.cnh or "-",
                "categoria_cnh": cliente.categoria_cnh or "-",
                "emissao_cnh": emissao_cnh_fmt,
                "vencimento_cnh": vencimento_cnh_fmt,
                "emissao_cnh_raw": (
                    cliente.emissao_cnh.strftime("%Y-%m-%d")
                    if cliente.emissao_cnh
                    else ""
                ),
                "vencimento_cnh_raw": (
                    cliente.vencimento_cnh.strftime("%Y-%m-%d")
                    if cliente.vencimento_cnh
                    else ""
                ),
                "telefone": cliente.telefone or "-",
                "cep": cliente.cep or "-",
                "endereco": cliente.endereco or "-",
                "numero": cliente.numero or "-",
                "complemento": cliente.complemento or "-",
                "cidade": cliente.cidade or "-",
                "bairro": cliente.bairro or "-",
                "estado": cliente.estado or "-",
                "status": cliente.status,
                "categoria": cliente.categoria or "-",
                "ultima_atualizacao": data_atualizacao_fmt,
                "valor_gasto": valor_gasto_fmt,
                "modo_valor_gasto": cliente.modo_valor_gasto or "-",
                "ultima_compra": ultima_compra_fmt,
            },
        })

    except Exception as erro:
        print(f"Erro ao editar cliente: {erro}")

        return JsonResponse(
            {
                "sucesso": False,
                "mensagem": f"Erro interno: {str(erro)}"
            },
            status=500
        )


@login_required
@require_POST
def excluir_cliente(request, cliente_id):
    try:
        cliente = get_object_or_404(Cliente, id=cliente_id)
        nome_cliente = cliente.nome
        tipo_cliente = cliente.tipo_cliente

        ClienteHistorico.objects.create(
            cliente=cliente,
            usuario=request.user,
            nome_cliente=nome_cliente,
            tipo_cliente=tipo_cliente,
            acao="Exclusão",
            descricao=(
                f"Cliente {nome_cliente} "
                f"foi excluído do sistema."
            )
        )

        cliente.delete()

        return JsonResponse({
            "sucesso": True,
            "mensagem": f"O cliente '{nome_cliente}' foi excluído com sucesso!"
        })

    except Exception as erro:
        print(f"Erro ao excluir cliente: {erro}")
        return JsonResponse({
            "sucesso": False,
            "mensagem": f"Erro interno ao excluir cliente: {str(erro)}"
        }, status=500)


# =========================================================
# ASSISTENTE IA
# =========================================================
@login_required
@require_POST
def chat_ia(request):

    try:

        dados = json.loads(request.body)

        mensagem = dados.get("mensagem", "").strip()
        historico = dados.get("historico", [])
        pagina_atual = dados.get("pagina_atual") or {}

        rota_atual = str(pagina_atual.get("rota", "")).strip()
        titulo_atual = str(pagina_atual.get("titulo", "")).strip()

        if not mensagem:
            return JsonResponse({
                "sucesso": False,
                "mensagem": "Digite uma pergunta."
            }, status=400)

        # =================================================
        # VERIFICA API KEY
        # =================================================
        api_key = settings.GROQ_API_KEY

        if not api_key:

            return JsonResponse({
                "sucesso": False,
                "mensagem": "A chave da API da Groq não está configurada."
            }, status=500)

        # =================================================
        # CLIENTE GROQ
        # =================================================
        client = Groq(
            api_key=api_key
        )

        # =================================================
        # MONTA AS MENSAGENS COM O CONTEXTO DA CONVERSA
        # =================================================
        mensagens = [
            {
                "role": "system",
                "content": f"""
        Você é o Assistente IA do Sistema de Gerenciamento.

        Você deve responder exclusivamente com base
        nas informações reais do sistema fornecidas abaixo.

        Não invente telas.
        Não invente botões.
        Não invente campos.
        Não invente funcionalidades.
        Não invente regras.

        Considere sempre o histórico recente da conversa e o contexto atual
        para entender referências como "qual página estou?", "nessa página",
        "esse botão" ou perguntas de continuação sobre o módulo anterior.

        CONTEXTO ATUAL DO USUÁRIO:
- Usuário conectado: {request.user.username}
- Página/Título aberto agora: {titulo_atual or "Não identificado"}
- Rota atual: {rota_atual or "Não identificada"}

        Se a informação não estiver na base de conhecimento e não fizer parte
        do contexto atual acima, diga claramente que você não possui essa informação.

        Responda em português do Brasil.

        BASE DE CONHECIMENTO DO SISTEMA:

        {CONHECIMENTO_SISTEMA}
        """
            }
        ]

        if isinstance(historico, list):
            for item in historico[-10:]:
                if not isinstance(item, dict):
                    continue
                role = item.get("role")
                content = str(item.get("content", "")).strip()
                if role in ("user", "assistant") and content:
                    mensagens.append({
                        "role": role,
                        "content": content
                    })

        mensagens.append({
            "role": "user",
            "content": mensagem
        })

        # =================================================
        # SOLICITA RESPOSTA À IA
        # =================================================
        resposta = client.chat.completions.create(

            model="openai/gpt-oss-120b",

            messages=mensagens,

            temperature=0.2,

            max_tokens=1000
        )

        # =================================================
        # PEGA A RESPOSTA
        # =================================================
        resposta_texto = (
            resposta.choices[0]
            .message
            .content
        )

        # =================================================
        # RETORNA PARA O JAVASCRIPT
        # =================================================
        return JsonResponse({

            "sucesso": True,

            "resposta": resposta_texto

        })

    except Exception as erro:

        print(
            f"Erro no Assistente IA: {erro}"
        )

        return JsonResponse({

            "sucesso": False,

            "mensagem":
                "Não foi possível obter uma resposta da IA."

        }, status=500)


@require_POST
@csrf_protect
def avaliar_assistente_ia(request):

    # Exige autenticação.
    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "sucesso": False,
                "mensagem": "É necessário estar autenticado.",
            },
            status=401,
        )

    # Lê o JSON enviado pelo JavaScript.
    try:
        dados = json.loads(request.body)

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {
                "sucesso": False,
                "mensagem": "Dados inválidos.",
            },
            status=400,
        )

    # Valida o identificador da resposta.
    try:
        resposta_id = uuid.UUID(
            str(dados.get("resposta_id", ""))
        )

    except (ValueError, TypeError, AttributeError):
        return JsonResponse(
            {
                "sucesso": False,
                "mensagem": "Identificador de resposta inválido.",
            },
            status=400,
        )

    # Aceita somente os dois tipos de avaliação.
    avaliacao = dados.get("avaliacao")

    if avaliacao not in ("positiva", "negativa"):
        return JsonResponse(
            {
                "sucesso": False,
                "mensagem": "Avaliação inválida.",
            },
            status=400,
        )

    # Cria a avaliação ou atualiza a existente.
    registro, criado = (
        AvaliacaoAssistenteIA.objects.update_or_create(
            usuario=request.user,
            resposta_id=resposta_id,
            defaults={
                "avaliacao": avaliacao,
                "pergunta": str(
                    dados.get("pergunta", "")
                )[:10000],
                "resposta": str(
                    dados.get("resposta", "")
                )[:20000],
            },
        )
    )

    return JsonResponse(
        {
            "sucesso": True,
            "mensagem": "Avaliação registrada com sucesso.",
            "avaliacao": registro.avaliacao,
            "nova": criado,
        }
    )


@login_required
@require_POST
def processar_cadastro_produtos_massa(request):
    """
    Cadastra produtos em massa com validação individual.
    Os dados são lidos diretamente do Excel original.
    Produtos inválidos não impedem o processamento das demais linhas.
    """
    logger = logging.getLogger(__name__)

    # =========================================
    # RECEBE E VALIDA O ARQUIVO ORIGINAL
    # =========================================

    arquivo_planilha = request.FILES.get("arquivo_planilha")

    if not arquivo_planilha:
        return JsonResponse({
            "status": "erro",
            "mensagem": "O arquivo original da planilha não foi enviado."
        }, status=400)

    try:
        token_planilha = validar_planilha_produtos(
            arquivo_planilha,
            request.user
        )

        if not token_planilha:
            return JsonResponse({
                "status": "erro",
                "mensagem": (
                    "Planilha não reconhecida, expirada ou já utilizada. "
                    "Baixe um novo modelo oficial."
                )
            }, status=400)

        # =========================================
        # CONSOME O TOKEN DE FORMA ATÔMICA
        # =========================================

        agora = timezone.now()

        token_consumido = TokenPlanilha.objects.filter(
            pk=token_planilha.pk,
            usuario=request.user.perfil,
            tipo="produto",
            utilizado=False,
            expira_em__gt=agora
        ).update(
            utilizado=True,
            utilizado_em=agora
        )

        if token_consumido != 1:
            return JsonResponse({
                "status": "erro",
                "mensagem": (
                    "Esta planilha já foi utilizada ou seu token expirou. "
                    "Baixe um novo modelo oficial."
                )
            }, status=400)

        # =========================================
        # LÊ E VALIDA O EXCEL
        # =========================================

        arquivo_planilha.seek(0)

        workbook = load_workbook(
            arquivo_planilha,
            read_only=True,
            data_only=True
        )

        try:
            aba = workbook[workbook.sheetnames[0]]

            cabecalhos_esperados = [
                "Produto",
                "Quantidade",
                "Valor Unitário",
                "Desconto",
                "Data do Cadastro",
                "Código do Item",
                "Cliente",
                "Descrição"
            ]

            cabecalhos_planilha = next(
                aba.iter_rows(
                    min_row=1,
                    max_row=1,
                    values_only=True
                ),
                None
            )

            if not cabecalhos_planilha:
                raise ValueError(
                    "A planilha não possui cabeçalhos."
                )

            cabecalhos_planilha = [
                str(valor or "").strip()
                for valor in cabecalhos_planilha[:8]
            ]

            if cabecalhos_planilha != cabecalhos_esperados:
                raise ValueError(
                    "Os cabeçalhos da planilha foram alterados ou "
                    "não correspondem ao modelo oficial de produtos."
                )

            # Verifica se existem colunas adicionais preenchidas.
            if len(cabecalhos_planilha) != 8:
                raise ValueError(
                    "A estrutura de colunas da planilha é inválida."
                )

            linhas = aba.iter_rows(
                min_row=2,
                values_only=True
            )

            produtos_recebidos = []

            for numero_linha, linha in enumerate(linhas, start=2):

                if not any(
                    str(valor or "").strip()
                    for valor in linha
                ):
                    continue

                if len(linha) < 8:
                    raise ValueError(
                        f"A linha {numero_linha} possui colunas incompletas."
                    )

                # Impede dados preenchidos fora das oito colunas oficiais.
                if any(
                    str(valor or "").strip()
                    for valor in linha[8:]
                ):
                    raise ValueError(
                        f"A linha {numero_linha} possui dados em "
                        "colunas não permitidas."
                    )

                produtos_recebidos.append({
                    "nome": linha[0],
                    "quantidade": linha[1],
                    "valor_unitario": linha[2],
                    "desconto": linha[3],
                    "data_cadastro": linha[4],
                    "codigo": linha[5],
                    "cliente": linha[6],
                    "descricao": linha[7],
                })

                if len(produtos_recebidos) > 500:
                    raise ValueError(
                        "O limite é de 500 produtos por importação."
                    )

        finally:
            workbook.close()
            arquivo_planilha.seek(0)

        if not produtos_recebidos:
            return JsonResponse({
                "status": "erro",
                "mensagem": "A planilha não contém produtos para cadastro."
            }, status=400)

    except ValueError as erro:
        return JsonResponse({
            "status": "erro",
            "mensagem": str(erro)
        }, status=400)

    except Exception:
        logger.exception(
            "Erro ao ler a planilha de cadastro em massa."
        )

        return JsonResponse({
            "status": "erro",
            "mensagem": (
                "Não foi possível ler a planilha. "
                "Verifique se o arquivo está íntegro."
            )
        }, status=400)

    # =========================================
    # INICIALIZA RESULTADOS
    # =========================================

    resultados = []
    cadastrados = 0
    rejeitados = 0

    # =========================================
    # CONVERSÃO DE DATA
    # =========================================

    def converter_data(valor):
        if not valor:
            raise ValueError(
                "A data de cadastro é obrigatória."
            )

        if isinstance(valor, datetime):
            return valor.date()

        if isinstance(valor, date):
            return valor

        valor = str(valor).strip()

        formatos = [
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%d-%m-%Y",
            "%Y/%m/%d",
            "%m/%d/%y",
            "%m/%d/%Y",
        ]

        for formato in formatos:
            try:
                return datetime.strptime(
                    valor,
                    formato
                ).date()
            except ValueError:
                continue

        raise ValueError(
            f"Data inválida: '{valor}'. "
            "Use DD/MM/AAAA ou uma data válida do Excel."
        )

    # =========================================
    # CONVERSÃO DE INTEIRO
    # =========================================

    def converter_inteiro(valor, campo):
        texto = str(
            valor if valor is not None else ""
        ).strip()

        if not texto:
            raise ValueError(
                f"O campo {campo} é obrigatório."
            )

        try:
            numero_decimal = Decimal(texto)
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(
                f"O campo {campo} deve conter um número inteiro válido."
            )

        if not numero_decimal.is_finite():
            raise ValueError(
                f"O campo {campo} deve conter um número inteiro válido."
            )

        if numero_decimal != numero_decimal.to_integral_value():
            raise ValueError(
                f"O campo {campo} deve conter um número inteiro."
            )

        numero = int(numero_decimal)

        if numero < 0:
            raise ValueError(
                f"O campo {campo} não pode ser negativo."
            )

        return numero

    # =========================================
    # PRÉ-CARREGA CLIENTES
    # =========================================

    clientes_por_nome = {}

    clientes = Cliente.objects.only(
        "id",
        "nome"
    ).iterator(chunk_size=1000)

    for cliente in clientes:
        chave = (
            cliente.nome or ""
        ).strip().casefold()

        if chave:
            clientes_por_nome.setdefault(
                chave,
                []
            ).append(cliente)

    # =========================================
    # PROCESSAR PRODUTO INDIVIDUALMENTE
    # =========================================

    def processar_produto(item):

        nome = str(
            item.get("nome") or ""
        ).strip()

        descricao = str(
            item.get("descricao") or ""
        ).strip()

        nome_cliente = str(
            item.get("cliente") or ""
        ).strip()

        if not nome:
            raise ValueError(
                "O nome do produto é obrigatório."
            )

        if len(nome) > 150:
            raise ValueError(
                "O nome do produto excede 150 caracteres."
            )

        if len(descricao) > 65535:
            raise ValueError(
                "A descrição do produto é muito extensa."
            )

        if not nome_cliente:
            raise ValueError(
                "A coluna Cliente não foi preenchida."
            )

        clientes_encontrados = clientes_por_nome.get(
            nome_cliente.casefold(),
            []
        )

        if not clientes_encontrados:
            raise ValueError(
                f"O cliente '{nome_cliente}' não está cadastrado no sistema."
            )

        if len(clientes_encontrados) > 1:
            raise ValueError(
                f"Mais de um cliente possui o nome '{nome_cliente}'. "
                "Informe um identificador único para evitar vínculo incorreto."
            )

        cliente_obj = clientes_encontrados[0]

        quantidade = converter_inteiro(
            item.get("quantidade"),
            "Quantidade"
        )

        valor_unitario = moeda_para_decimal(
            str(
                item.get("valor_unitario") or ""
            ).strip()
        )

        desconto_texto = str(
            item.get("desconto") or ""
        ).strip()

        if not desconto_texto:
            desconto = Decimal("0")
        else:
            try:
                desconto = porcentagem_para_decimal(
                    desconto_texto
                )
            except (InvalidOperation, ValueError):
                raise ValueError(
                    "Desconto inválido. Informe um número entre 0 e 100 "
                    "ou deixe a célula em branco."
                )

        if desconto < 0 or desconto > 100:
            raise ValueError(
                "Desconto inválido. Informe um número entre 0 e 100."
            )

        data_cadastro = converter_data(
            item.get("data_cadastro")
        )

        if valor_unitario < Decimal("0"):
            raise ValueError(
                "O valor unitário não pode ser negativo."
            )

        total_sem_desconto = (
            quantidade * valor_unitario
        )

        valor_desconto = (
            total_sem_desconto *
            (desconto / Decimal("100"))
        )

        total_com_desconto = (
            total_sem_desconto - valor_desconto
        )

        codigo = (
            f"PROD-{uuid.uuid4().hex.upper()}"
        )

        produto = Produto(
            nome=nome,
            codigo=codigo,
            descricao=descricao,
            cliente=cliente_obj,
            quantidade=quantidade,
            valor_unitario=valor_unitario,
            desconto=desconto,
            valor_total=total_com_desconto,
            total_sem_desconto=total_sem_desconto,
            total_com_desconto=total_com_desconto,
            data_cadastro=data_cadastro,
            criado_por=request.user,
            status_saida=0,
        )

        produto.full_clean(
            validate_unique=False
        )

        with transaction.atomic():
            produto.save()

        return produto

    # =========================================
    # PROCESSAMENTO INDIVIDUAL DAS LINHAS
    # =========================================

    for indice, item in enumerate(
        produtos_recebidos,
        start=1
    ):

        nome_produto = str(
            item.get("nome") or ""
        ).strip()

        codigo_planilha = str(
            item.get("codigo") or ""
        ).strip()

        try:
            produto = processar_produto(item)

            cadastrados += 1

            resultados.append({
                "linha": indice + 1,
                "status": "sucesso",
                "produto": produto.nome,
                "codigo": produto.codigo,
                "cliente": produto.cliente.nome,
                "mensagem": "Produto cadastrado com sucesso."
            })

        except (
            ValueError,
            InvalidOperation,
            ValidationError
        ) as erro:

            rejeitados += 1

            if isinstance(erro, ValidationError):

                if hasattr(erro, "message_dict"):
                    detalhes = []

                    for campo, mensagens in erro.message_dict.items():
                        detalhes.extend(
                            f"{campo}: {mensagem}"
                            for mensagem in mensagens
                        )

                    mensagem_erro = "; ".join(detalhes)

                else:
                    mensagem_erro = "; ".join(
                        erro.messages
                    )

            else:
                mensagem_erro = str(erro)

            resultados.append({
                "linha": indice + 1,
                "status": "erro",
                "produto": nome_produto,
                "codigo": codigo_planilha,
                "mensagem": mensagem_erro
            })

        except Exception:

            rejeitados += 1

            logger.exception(
                "Erro inesperado no cadastro em massa. "
                "Linha: %s | Produto: %s",
                indice + 1,
                nome_produto or "Sem nome"
            )

            resultados.append({
                "linha": indice + 1,
                "status": "erro",
                "produto": nome_produto or "Produto sem nome",
                "codigo": codigo_planilha,
                "mensagem": (
                    "Erro interno ao cadastrar o produto. "
                    "Consulte os logs do servidor."
                )
            })

    # =========================================
    # RETORNA RESULTADO DO PROCESSAMENTO
    # =========================================
    return JsonResponse({
        "status": "ok",
        "mensagem": "Processamento concluído.",
        "total_recebido": len(produtos_recebidos),
        "cadastrados": cadastrados,
        "rejeitados": rejeitados,
        "resultados": resultados
    })


def validar_planilha_usuarios(arquivo, usuario):
    """
    Confere se a planilha é uma planilha oficial de usuários
    e localiza o token correspondente ao usuário logado.
    """

    if not arquivo:
        raise ValueError("Nenhuma planilha foi enviada.")

    try:
        arquivo.seek(0)

        workbook = load_workbook(
            arquivo,
            read_only=True,
            data_only=True
        )

        if "_VALIDACAO" not in workbook.sheetnames:
            workbook.close()
            raise ValueError("Planilha sem identificação de segurança.")

        planilha_validacao = workbook["_VALIDACAO"]

        identificador = planilha_validacao["A1"].value
        versao = planilha_validacao["A2"].value
        token = planilha_validacao["A3"].value

        workbook.close()

        if identificador != "PLANILHA_USUARIOS":
            raise ValueError("Esta não é uma planilha de usuários válida.")

        if str(versao) != "1.0":
            raise ValueError("Versão da planilha não suportada.")

        if not token:
            raise ValueError("Token de segurança não encontrado.")

        arquivo.seek(0)

        token_planilha = localizar_token_planilha(
            token=token,
            tipo="usuario",
            usuario=usuario.perfil
        )

        if not token_planilha:
            raise ValueError("Token inválido ou não pertence a este usuário.")

        return token_planilha

    except ValueError:
        raise

    except Exception:
        raise ValueError("Não foi possível validar a planilha enviada.")

    finally:
        arquivo.seek(0)


@login_required
@require_POST
def processar_cadastro_usuarios_massa(request):

    arquivo = request.FILES.get("arquivo_planilha")

    if not arquivo:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Selecione uma planilha para importar."
        }, status=400)

    if not arquivo.name.lower().endswith(".xlsx"):
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Envie uma planilha no formato .xlsx."
        }, status=400)

    try:
        token_planilha = validar_planilha_usuarios(
            arquivo,
            request.user
        )

    except ValueError as erro:
        return JsonResponse({
            "sucesso": False,
            "mensagem": str(erro)
        }, status=400)

    # Consome o token atomicamente para impedir reutilização.
    agora = timezone.now()

    token_consumido = TokenPlanilha.objects.filter(
        pk=token_planilha.pk,
        usuario=request.user.perfil,
        tipo="usuario",
        utilizado=False,
        expira_em__gt=agora
    ).update(
        utilizado=True,
        utilizado_em=agora
    )

    if token_consumido != 1:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Token expirado ou já utilizado. Baixe uma nova planilha."
        }, status=400)

    try:
        arquivo.seek(0)

        workbook = load_workbook(
            arquivo,
            read_only=True,
            data_only=True
        )

        planilha = workbook.active

        cabecalhos_esperados = [
            "Nome",
            "Usuário",
            "CEP",
            "Endereço",
            "Número",
            "Cidade",
            "Bairro",
            "Estado",
            "Complemento",
            "Telefone",
            "E-mail",
            "Data de Nascimento",
            "RG",
            "CPF",
            "CNPJ",
        ]

        cabecalhos_recebidos = [
            str(celula or "").strip()
            for celula in next(
                planilha.iter_rows(min_row=1, max_row=1, values_only=True)
            )
        ]

        if cabecalhos_recebidos != cabecalhos_esperados:
            workbook.close()

            return JsonResponse({
                "sucesso": False,
                "mensagem": (
                    "Os cabeçalhos da planilha não correspondem "
                    "ao modelo oficial de cadastro de usuários."
                )
            }, status=400)

        # Verifica se existem dados fora das 17 colunas esperadas.
        linhas = list(
            planilha.iter_rows(
                min_row=2,
                max_col=16,
                values_only=True
            )
        )

        if any(
            any(valor is not None for valor in linha[15:])
            for linha in linhas
        ):
            workbook.close()

            return JsonResponse({
                "sucesso": False,
                "mensagem": "A planilha contém dados fora das colunas permitidas."
            }, status=400)

        linhas_com_dados = [
            linha[:15]
            for linha in linhas
            if any(
                valor is not None and str(valor).strip()
                for valor in linha[:15]
            )
        ]

        if len(linhas_com_dados) > 500:
            workbook.close()

            return JsonResponse({
                "sucesso": False,
                "mensagem": "O limite máximo é de 500 usuários por importação."
            }, status=400)

        workbook.close()

    except Exception:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Não foi possível ler a planilha. Verifique o arquivo."
        }, status=400)

    dados_existentes = carregar_dados_existentes()

    cadastrados = []
    rejeitados = []

    for numero_linha, linha in enumerate(linhas_com_dados, start=2):

        dados_linha = dados_existentes.copy()

        try:
            (
                nome,
                username,
                cep,
                endereco,
                numero,
                cidade,
                bairro,
                estado,
                complemento,
                telefone,
                email,
                data_nascimento,
                rg,
                cpf,
                cnpj,
            ) = linha

            # Normalização dos campos textuais.
            nome = str(nome or "").strip()
            username = str(username or "").strip()
            endereco = str(endereco or "").strip()
            numero = str(numero or "").strip()
            cidade = str(cidade or "").strip()
            bairro = str(bairro or "").strip()
            estado = str(estado or "").strip().upper()
            complemento = str(complemento or "").strip()

            if not nome:
                raise ValueError("Nome não informado.")

            if not username:
                raise ValueError("Nome de usuário não informado.")

            if not email:
                raise ValueError("E-mail não informado.")

            email = validar_email(email)

            telefone = formatar_telefone(telefone)
            cep = formatar_cep(cep)

            cpf = formatar_cpf(cpf)
            cnpj = formatar_cnpj(cnpj)
            rg = formatar_rg(rg)

            # Verifica duplicidades no banco e na própria planilha.
            verificar_duplicidade("username", username, dados_linha)
            verificar_duplicidade("email", email, dados_linha)
            verificar_duplicidade("telefone", telefone, dados_linha)
            verificar_duplicidade("rg", rg, dados_linha)
            verificar_duplicidade("cpf", cpf, dados_linha)
            verificar_duplicidade("cnpj", cnpj, dados_linha)

            # Valida a senha conforme AUTH_PASSWORD_VALIDATORS.
            usuario_validacao = User(
                username=username,
                email=email,
                first_name=nome
            )

            senha_temporaria = gerar_senha_temporaria(
                usuario_validacao
            )

            # Validação dos demais campos.
            if estado and len(estado) != 2:
                raise ValueError("Estado deve possuir 2 caracteres.")

            if data_nascimento:
                if isinstance(data_nascimento, datetime):
                    data_nascimento = data_nascimento.date()

                elif isinstance(data_nascimento, date):
                    pass

                else:
                    data_nascimento = datetime.strptime(
                        str(data_nascimento).strip(),
                        "%d/%m/%Y"
                    ).date()

            # Criação do usuário e perfil em uma única transação.
            with transaction.atomic():

                usuario = User.objects.create_user(
                    username=username,
                    email=email,
                    password=senha_temporaria,
                    first_name=nome
                )

                perfil = usuario.perfil

                perfil.cep = cep
                perfil.endereco = endereco
                perfil.numero = numero
                perfil.cidade = cidade
                perfil.bairro = bairro
                perfil.estado = estado
                perfil.complemento = complemento
                perfil.telefone = telefone
                perfil.data_nascimento = data_nascimento
                perfil.rg = rg
                perfil.cpf = cpf
                perfil.cnpj = cnpj

                # Todos começam com acesso de usuário.
                perfil.acesso = "Usuário"

                perfil.save()

            # Reserva os valores somente após o cadastro concluído.
            dados_existentes["username"].add(username.casefold())
            dados_existentes["email"].add(email.casefold())
            dados_existentes["telefone"].add(somente_numeros(telefone))

            if rg:
                dados_existentes["rg"].add(somente_numeros(rg))

            if cpf:
                dados_existentes["cpf"].add(somente_numeros(cpf))

            if cnpj:
                dados_existentes["cnpj"].add(somente_numeros(cnpj))

            cadastrados.append({
                "linha": numero_linha,
                "nome": nome,
                "username": username,
                "senha": senha_temporaria,
                "status": "Cadastrado"
            })

        except ValueError as erro:
            rejeitados.append({
                "linha": numero_linha,
                "nome": str(linha[0] or ""),
                "motivo": str(erro)
            })

        except Exception as erro:
            logger.exception(
                "Erro ao cadastrar usuário na linha %s",
                numero_linha
            )

            rejeitados.append({
                "linha": numero_linha,
                "nome": str(linha[0] or ""),
                "motivo": "Erro interno ao cadastrar este usuário."
            })

    resposta = JsonResponse({
        "sucesso": True,
        "total_recebido": len(linhas_com_dados),
        "cadastrados": len(cadastrados),
        "rejeitados": len(rejeitados),
        "resultados": cadastrados,
        "erros": rejeitados,
    })

    resposta["Cache-Control"] = "no-store, private"

    return resposta


def gerar_senha_temporaria(usuario):
    caracteres = (
        "abcdefghijkmnopqrstuvwxyz"
        "ABCDEFGHJKLMNPQRSTUVWXYZ"
        "23456789"
        "!@#$%&*"
    )

    for _ in range(10):
        senha = get_random_string(
            length=24,
            allowed_chars=caracteres
        )

        try:
            validate_password(senha, user=usuario)
            return senha

        except ValidationError:
            continue

    raise RuntimeError(
        "Não foi possível gerar uma senha válida."
    )


@login_required
def pagina_inicial_usuario(request):

    preferencias, _ = PreferenciasUsuario.objects.get_or_create(
        usuario=request.user
    )

    paginas = {
        "dashboard": "dashboard",
        "estoque": "estoque",
        "produtos": "produtos",
        "clientes": "clientes",
        "relatorios": "relatorios",
    }

    destino = paginas.get(
        preferencias.pagina_inicial,
        "dashboard"
    )

    try:
        reverse(destino)

    except NoReverseMatch:
        destino = "dashboard"

    return redirect(destino)


def usuario_eh_administrador(usuario):
    """
    Administrador do Sistema ou Superusuário Django.
    """
    if usuario.is_superuser:
        return True

    acesso = PerfilUsuario.objects.filter(
        usuario=usuario
    ).values_list("acesso", flat=True).first()

    return (acesso or "").strip().casefold() == "administrador"


def aplicar_nivel_acesso(
    usuario,
    perfil,
    acesso_raw,
    solicitante_superuser=False
):
    acesso = (acesso_raw or "").strip()
    acesso_norm = acesso.casefold()

    perfis_validos = {
        "administrador": "Administrador",
        "gerente": "Gerente",
        "analista": "Analista",
        "assistente": "Assistente",
        "usuário": "Usuário",
        "convidado": "Convidado",
        "superusuário": "Superusuário",
        "superusuario": "Superusuário",
    }

    if acesso_norm not in perfis_validos:
        raise ValueError("Selecione um perfil de acesso válido.")

    acesso_final = perfis_validos[acesso_norm]

    if acesso_final == "Superusuário":
        if not solicitante_superuser:
            raise PermissionError(
                "Somente um Superusuário pode gerenciar contas de Superusuário."
            )

        usuario.is_staff = True
        usuario.is_superuser = True

    else:
        usuario.is_staff = False
        usuario.is_superuser = False

    perfil.acesso = acesso_final


def enviar_telegram_suporte(
    texto: str,
    reply_to_message_id: int | None = None,
    reply_markup: dict | None = None,
    parse_mode: str | None = None,
    message_thread_id: int | str | None = None,
):
    """Envia mensagem para o chat do atendente no Telegram e retorna o message_id enviado."""
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "").strip()

    if not token or not chat_id:
        print("Erro Telegram: TELEGRAM_BOT_TOKEN ou TELEGRAM_CHAT_ID não configurado.")
        return None

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": int(chat_id),
        "text": texto,
    }
    if message_thread_id:
        payload["message_thread_id"] = int(message_thread_id)
    if reply_to_message_id:
        payload["reply_to_message_id"] = int(reply_to_message_id)
    if reply_markup:
        payload["reply_markup"] = reply_markup
    if parse_mode:
        payload["parse_mode"] = parse_mode

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("ok"):
                return str(data.get("result", {}).get("message_id", ""))
            print(f"Erro ao enviar Telegram: {data}")
            return None
    except Exception as erro:
        print(f"Erro ao enviar Telegram: {erro}")
        return None


# =========================================================
# WEBHOOK DO TELEGRAM (TELEGRAM -> SIGO)
# =========================================================
@csrf_exempt
def telegram_webhook(request):
    if request.method == "POST":
        try:
            payload = json.loads(request.body)

            callback = payload.get("callback_query")
            if callback:
                cb_id = callback.get("id", "")
                cb_chat_id = str(callback.get("message", {}).get("chat", {}).get("id", ""))
                chat_esperado = getattr(settings, "TELEGRAM_CHAT_ID", "").strip()
                if chat_esperado and cb_chat_id != chat_esperado:
                    responder_callback_telegram(cb_id, "Não autorizado.")
                    return HttpResponse("OK", status=200)

                dados_cb = callback.get("data") or ""
                if dados_cb.startswith("encerrar_chamado:"):
                    try:
                        chamado_id = int(dados_cb.split(":", 1)[1])
                        chamado = ChamadoSuporte.objects.filter(id=chamado_id).first()
                        if chamado:
                            encerrar_chamado_telegram(chamado)
                            responder_callback_telegram(cb_id, f"Chamado #{chamado.id} encerrado.")
                        else:
                            responder_callback_telegram(cb_id, "Chamado não encontrado.")
                    except ValueError:
                        responder_callback_telegram(cb_id, "ID inválido.")
                return HttpResponse("OK", status=200)

            msg = payload.get("message") or payload.get("edited_message") or {}

            if not msg:
                return HttpResponse("OK", status=200)

            # Garante que apenas mensagens do seu chat autorizado sejam aceitas
            chat_id = str(msg.get("chat", {}).get("id", ""))
            print("DEBUG TELEGRAM CHAT_ID:", chat_id, "THREAD_ID:", msg.get("message_thread_id"))
            chat_esperado = getattr(settings, "TELEGRAM_CHAT_ID", "").strip()
            if chat_esperado and chat_id != chat_esperado:
                return HttpResponse("OK", status=200)

            texto_resposta = (msg.get("text") or "").strip()
            foto_lista = msg.get("photo") or []
            imagem_url = None

            foto_lista = msg.get("photo") or []
            video_obj = msg.get("video") or msg.get("animation") or {}
            doc_obj = msg.get("document") or {}

            if not texto_resposta and (foto_lista or video_obj or doc_obj):
                token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
                file_id = ""
                limite_tg = LIMITE_ARQUIVO_BYTES
                ext_padrao = ".bin"

                if foto_lista:
                    file_id = foto_lista[-1].get("file_id", "")
                    limite_tg = LIMITE_IMAGEM_BYTES
                    ext_padrao = ".jpg"
                elif video_obj:
                    file_id = video_obj.get("file_id", "")
                    limite_tg = LIMITE_VIDEO_BYTES
                    ext_padrao = ".mp4"
                elif doc_obj:
                    file_id = doc_obj.get("file_id", "")
                    limite_tg = LIMITE_ARQUIVO_BYTES
                    nome_doc = doc_obj.get("file_name") or ""
                    ext_padrao = os.path.splitext(nome_doc)[1].lower() or ".bin"

                if token and file_id:
                    info_req = urllib.request.Request(
                        f"https://api.telegram.org/bot{token}/getFile?file_id={file_id}"
                    )
                    with urllib.request.urlopen(info_req, timeout=10) as resp:
                        file_info = json.loads(resp.read().decode("utf-8"))
                    info_res = file_info.get("result", {})
                    file_path = info_res.get("file_path", "")
                    file_size = int(info_res.get("file_size") or 0)

                    if file_size and file_size > limite_tg:
                        mb_max = limite_tg // (1024 * 1024)
                        enviar_telegram_suporte(
                            f"⚠️ Arquivo maior que o limite permitido ({mb_max} MB) para exibição no SIGO."
                        )
                        return HttpResponse("OK", status=200)

                    if file_path:
                        ext = os.path.splitext(file_path)[1].lower() or ext_padrao
                        arq_req = urllib.request.Request(
                            f"https://api.telegram.org/file/bot{token}/{file_path}"
                        )
                        with urllib.request.urlopen(arq_req, timeout=30) as arq_resp:
                            conteudo_arq = arq_resp.read()

                        if len(conteudo_arq) > limite_tg:
                            mb_max = limite_tg // (1024 * 1024)
                            enviar_telegram_suporte(
                                f"⚠️ Arquivo maior que o limite permitido ({mb_max} MB) para exibição no SIGO."
                            )
                            return HttpResponse("OK", status=200)

                        nome_salvo = default_storage.save(
                            f"suporte/tg_{msg.get('message_id')}{ext}",
                            ContentFile(conteudo_arq),
                        )
                        midia_url = f"{settings.MEDIA_URL.rstrip('/')}/{nome_salvo.lstrip('/')}"
                        legenda = (msg.get("caption") or "").strip()
                        texto_resposta = (
                            f"{legenda}\n{midia_url}".strip()
                            if legenda
                            else midia_url
                        )

            if not texto_resposta and foto_lista:
                token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
                file_id = foto_lista[-1].get("file_id")
                if token and file_id:
                    info_req = urllib.request.Request(
                        f"https://api.telegram.org/bot{token}/getFile?file_id={file_id}"
                    )
                    with urllib.request.urlopen(info_req, timeout=10) as resp:
                        file_info = json.loads(resp.read().decode("utf-8"))
                    file_path = file_info.get("result", {}).get("file_path", "")
                    if file_path:
                        ext = os.path.splitext(file_path)[1] or ".jpg"
                        arq_req = urllib.request.Request(
                            f"https://api.telegram.org/file/bot{token}/{file_path}"
                        )
                        with urllib.request.urlopen(arq_req, timeout=15) as arq_resp:
                            conteudo_img = arq_resp.read()
                        nome_salvo = default_storage.save(
                            f"suporte/tg_{msg.get('message_id')}{ext}",
                            ContentFile(conteudo_img),
                        )
                        imagem_url = f"{settings.MEDIA_URL.rstrip('/')}/{nome_salvo.lstrip('/')}"
                        legenda = (msg.get("caption") or "").strip()
                        texto_resposta = (
                            f"{legenda}\n{imagem_url}".strip()
                            if legenda
                            else imagem_url
                        )

            if not texto_resposta:
                return HttpResponse("OK", status=200)

            if texto_resposta == "/start":
                enviar_telegram_suporte("✅ Bot do SIGO conectado! As respostas aqui aparecerão no chat do sistema.")
                return HttpResponse("OK", status=200)

            reply_msg_id = msg.get("reply_to_message", {}).get("message_id")
            chamado = None

            # 1. Identifica o chamado pela mensagem que você respondeu (reply) no Telegram
            if reply_msg_id:
                msg_origem = (
                    MensagemSuporte.objects
                    .filter(whatsapp_message_id=str(reply_msg_id))
                    .select_related("chamado")
                    .first()
                )
                if msg_origem:
                    chamado = msg_origem.chamado

            # 2. Fallback: prefixo "#12 texto" ou último chamado ativo
            if not chamado:
                match = re.match(r"^#(\d+)\s+(.+)$", texto_resposta, re.DOTALL)
                if match:
                    chamado_id = int(match.group(1))
                    texto_resposta = match.group(2).strip()
                    chamado = ChamadoSuporte.objects.filter(
                        id=chamado_id,
                        status__in=["aberto", "em_atendimento"],
                    ).first()
                else:
                    chamado = (
                        ChamadoSuporte.objects
                        .filter(status__in=["aberto", "em_atendimento"])
                        .order_by("-atualizado_em")
                        .first()
                    )

            if not chamado:
                enviar_telegram_suporte("⚠️ Não há nenhum chamado ativo no momento.")
                return HttpResponse("OK", status=200)

            # Comando rápido para encerrar o atendimento direto pelo Telegram
            if texto_resposta.lower() in ("/encerrar", "encerrar"):
                chamado.status = "encerrado"
                chamado.encerrado_em = timezone.now()
                chamado.save(update_fields=["status", "encerrado_em", "atualizado_em"])

                MensagemSuporte.objects.create(
                    chamado=chamado,
                    remetente="sistema",
                    conteudo="O atendente encerrou este atendimento. Você voltou para o Assistente IA.",
                )
                enviar_telegram_suporte(f"🔒 Chamado #{chamado.id} encerrado.")
                return HttpResponse("OK", status=200)

            # Registra a resposta para aparecer no chat do SIGO
            chamado.status = "em_atendimento"
            chamado.save(update_fields=["status", "atualizado_em"])

            MensagemSuporte.objects.create(
                chamado=chamado,
                remetente="atendente",
                conteudo=texto_resposta,
                whatsapp_message_id=str(msg.get("message_id", "")),
            )

        except Exception as erro:
            print(f"Erro no telegram_webhook: {erro}")

        return HttpResponse("OK", status=200)

    return HttpResponse(status=405)


@login_required
@require_POST
def suporte_enviar(request):
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.POST
    else:
        try:
            data = json.loads(request.body or "{}")
        except json.JSONDecodeError:
            data = request.POST

    mensagem_texto = (data.get("mensagem") or "").strip()
    arquivo_enviado = request.FILES.get("imagem") or request.FILES.get("arquivo")
    apenas_midia = str(data.get("apenas_midia") or "").strip() == "1"

    if not mensagem_texto and not arquivo_enviado:
        return JsonResponse(
            {"sucesso": False, "mensagem": "Mensagem vazia."},
            status=400,
        )

    tipo_midia = None
    conteudo_arq = None
    nome_arquivo_salvo = None
    arquivo_url = None

    if arquivo_enviado:
        tipo_midia, ext_midia, limite_bytes = _classificar_midia(
            arquivo_enviado.name or "anexo",
            getattr(arquivo_enviado, "content_type", ""),
        )
        conteudo_arq = arquivo_enviado.read()
        if len(conteudo_arq) > limite_bytes:
            mb_limite = limite_bytes // (1024 * 1024)
            return JsonResponse(
                {
                    "sucesso": False,
                    "mensagem": f"O arquivo excede o limite máximo de {mb_limite} MB para {tipo_midia}.",
                },
                status=400,
            )

        nome_arquivo_salvo = (
            f"sigo_{request.user.id}_{int(timezone.now().timestamp())}{ext_midia}"
        )
        nome_salvo = default_storage.save(
            f"suporte/{nome_arquivo_salvo}",
            ContentFile(conteudo_arq),
        )
        arquivo_url = f"{settings.MEDIA_URL.rstrip('/')}/{nome_salvo.lstrip('/')}"

    if apenas_midia and arquivo_enviado:
        return JsonResponse({
            "sucesso": True,
            "imagem_url": arquivo_url if tipo_midia == "imagem" else None,
            "arquivo_url": arquivo_url,
            "tipo_midia": tipo_midia,
            "apenas_midia": True,
        })

    chamado = (
        ChamadoSuporte.objects
        .filter(usuario=request.user, status__in=["aberto", "em_atendimento"])
        .order_by("-atualizado_em")
        .first()
    )

    usuario_nome_puro = request.user.get_full_name() or request.user.username

    novo_chamado = False
    if not chamado:
        chamado = ChamadoSuporte.objects.create(
            usuario=request.user,
            status="aberto",
        )
        novo_chamado = True

        thread_criado = criar_topico_telegram_chamado(
            chamado_id=chamado.id,
            titulo_usuario=usuario_nome_puro,
        )
        if thread_criado:
            chamado.telegram_thread_id = thread_criado
            chamado.save(update_fields=["telegram_thread_id"])

    thread_id = getattr(chamado, "telegram_thread_id", None) or None

    conteudo_banco = (
        f"{mensagem_texto}\n{arquivo_url}".strip()
        if arquivo_url
        else mensagem_texto
    )

    msg_usuario = MensagemSuporte.objects.create(
        chamado=chamado,
        remetente="usuario",
        conteudo=conteudo_banco,
    )

    historico_bruto = data.get("historico_chat") or []
    if isinstance(historico_bruto, str):
        try:
            historico_bruto = json.loads(historico_bruto)
        except json.JSONDecodeError:
            historico_bruto = []

    pagina_info = data.get("pagina_atual")
    if isinstance(pagina_info, str):
        try:
            pagina_info = json.loads(pagina_info)
        except json.JSONDecodeError:
            pagina_info = {}
    rota_atual = ""
    if isinstance(pagina_info, dict):
        rota_atual = _escapar_html_tg(str(pagina_info.get("rota") or "").strip())

    usuario_nome = _escapar_html_tg(usuario_nome_puro)
    usuario_login = _escapar_html_tg(request.user.username)
    msg_escapada = _escapar_html_tg(mensagem_texto)

    titulo_chamado = (
        f"🆕 <b>Novo Chamado #{chamado.id}</b>"
        if novo_chamado
        else f"💬 <b>Chamado #{chamado.id}</b>"
    )
    cabecalho_linhas = [
        titulo_chamado,
        f"👤 <b>Usuário:</b> {usuario_nome} <code>(@{usuario_login})</code>",
    ]
    if rota_atual and novo_chamado:
        cabecalho_linhas.append(f"📍 <b>Página:</b> <code>{rota_atual}</code>")

    cabecalho_html = "\n".join(cabecalho_linhas)
    corpo_msg_html = (
        f"\n\n💬 <b>Mensagem:</b>\n{msg_escapada}" if msg_escapada else ""
    )

    bloco_historico_html = (
        _montar_bloco_historico_tg(historico_bruto) if novo_chamado else ""
    )

    # Legenda de mídia no Telegram tem limite de 1024 caracteres; em texto livre vai junto
    legenda_midia = (
        f"{cabecalho_linhas[0]}\n👤 {usuario_nome}\n{mensagem_texto}".strip()[:1024]
    )
    texto_telegram_html = (
        f"{cabecalho_html}{corpo_msg_html}{bloco_historico_html}".strip()
    )
    if len(texto_telegram_html) > 4050:
        texto_telegram_html = texto_telegram_html[:4047] + "..."

    teclado_encerrar = None
    if novo_chamado:
        teclado_encerrar = {
            "inline_keyboard": [
                [
                    {
                        "text": f"🔒 Encerrar Chamado #{chamado.id}",
                        "callback_data": f"encerrar_chamado:{chamado.id}",
                    }
                ]
            ]
        }

    if conteudo_arq is not None:
        if tipo_midia == "imagem":
            msg_id_telegram = enviar_foto_telegram_suporte(
                conteudo_bytes=conteudo_arq,
                nome_arquivo=nome_arquivo_salvo,
                legenda=legenda_midia,
                reply_markup=teclado_encerrar,
                message_thread_id=thread_id,
            )
        elif tipo_midia == "video":
            msg_id_telegram = enviar_video_telegram_suporte(
                conteudo_bytes=conteudo_arq,
                nome_arquivo=nome_arquivo_salvo,
                legenda=legenda_midia,
                reply_markup=teclado_encerrar,
                message_thread_id=thread_id,
            )
        else:
            msg_id_telegram = enviar_documento_telegram_suporte(
                conteudo_bytes=conteudo_arq,
                nome_arquivo=nome_arquivo_salvo,
                legenda=legenda_midia,
                reply_markup=teclado_encerrar,
                message_thread_id=thread_id,
            )

        if bloco_historico_html:
            msg_hist_html = (
                f"📌 <b>Chamado #{chamado.id}</b>{bloco_historico_html}"[:4050]
            )
            enviar_telegram_suporte(
                msg_hist_html,
                parse_mode="HTML",
                message_thread_id=thread_id,
            )
    else:
        msg_id_telegram = enviar_telegram_suporte(
            texto_telegram_html,
            reply_markup=teclado_encerrar,
            parse_mode="HTML",
            message_thread_id=thread_id,
        )

    if msg_id_telegram:
        msg_usuario.whatsapp_message_id = msg_id_telegram
        msg_usuario.save(update_fields=["whatsapp_message_id"])

    return JsonResponse({
        "sucesso": True,
        "chamado_id": chamado.id,
        "mensagem_id": msg_usuario.id,
        "novo_chamado": novo_chamado,
        "imagem_url": arquivo_url if tipo_midia == "imagem" else None,
        "arquivo_url": arquivo_url,
        "tipo_midia": tipo_midia,
    })


@login_required
def suporte_mensagens(request):
    try:
        ultimo_id = int(request.GET.get("ultimo_id", 0))
    except ValueError:
        ultimo_id = 0

    chamado = (
        ChamadoSuporte.objects
        .filter(usuario=request.user)
        .order_by("-atualizado_em")
        .first()
    )

    if not chamado:
        return JsonResponse({
            "sucesso": True,
            "ativo": False,
            "chamado_id": None,
            "mensagens": [],
        })

    ativo = chamado.status in ("aberto", "em_atendimento")
    qs = MensagemSuporte.objects.filter(chamado=chamado, id__gt=ultimo_id).order_by("id")
    mensagens = [
        {
            "id": m.id,
            "remetente": m.remetente,
            "conteudo": m.conteudo,
            "hora": timezone.localtime(m.criado_em).strftime("%H:%M") if hasattr(m, "criado_em") and m.criado_em else "",
        }
        for m in qs
    ]

    return JsonResponse({
        "sucesso": True,
        "ativo": ativo,
        "chamado_id": chamado.id,
        "mensagens": mensagens,
    })


@login_required
@require_POST
def suporte_encerrar(request):
    chamado = (
        ChamadoSuporte.objects
        .filter(usuario=request.user, status__in=["aberto", "em_atendimento"])
        .order_by("-atualizado_em")
        .first()
    )

    if chamado:
        chamado.status = "encerrado"
        chamado.encerrado_em = timezone.now()
        chamado.save(update_fields=["status", "encerrado_em", "atualizado_em"])

        MensagemSuporte.objects.create(
            chamado=chamado,
            remetente="sistema",
            conteudo="Atendimento humano encerrado. Você voltou para o Assistente IA.",
        )
        enviar_telegram_suporte(f"🔒 Chamado #{chamado.id} encerrado pelo usuário no SIGO.")

    return JsonResponse({"sucesso": True})


def encerrar_chamado_telegram(chamado):
    """Encerra o chamado no banco, registra mensagem de sistema e avisa no Telegram."""
    if chamado.status == "encerrado":
        enviar_telegram_suporte(f"ℹ️ Chamado #{chamado.id} já estava encerrado.")
        return

    chamado.status = "encerrado"
    chamado.encerrado_em = timezone.now()
    chamado.save(update_fields=["status", "encerrado_em", "atualizado_em"])

    MensagemSuporte.objects.create(
        chamado=chamado,
        remetente="sistema",
        conteudo="O atendente encerrou este atendimento. Você voltou para o Assistente IA.",
    )
    enviar_telegram_suporte(f"🔒 Chamado #{chamado.id} encerrado.")


def responder_callback_telegram(callback_query_id: str, texto: str = "Chamado encerrado!"):
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
    if not token or not callback_query_id:
        return
    url = f"https://api.telegram.org/bot{token}/answerCallbackQuery"
    payload = {
        "callback_query_id": callback_query_id,
        "text": texto,
        "show_alert": False,
    }
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as erro:
        print(f"Erro answerCallbackQuery Telegram: {erro}")


def _enviar_multipart_telegram(
    endpoint: str,
    campo_arquivo: str,
    conteudo_bytes: bytes,
    nome_arquivo: str,
    legenda: str = "",
    reply_markup: dict | None = None,
    timeout: int = 30,
):
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return None

    boundary = "----SIGOBoundary7MA4YWxkTrZu0gW"
    linhas = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{int(chat_id)}\r\n'.encode("utf-8")
    ]
    if legenda:
        linhas.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{legenda}\r\n'.encode("utf-8")
        )
    if reply_markup:
        linhas.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="reply_markup"\r\n\r\n{json.dumps(reply_markup)}\r\n'.encode("utf-8")
        )

    linhas.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{campo_arquivo}"; filename="{nome_arquivo}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode("utf-8")
        + conteudo_bytes
        + b"\r\n"
    )
    linhas.append(f"--{boundary}--\r\n".encode("utf-8"))
    corpo = b"".join(linhas)

    url = f"https://api.telegram.org/bot{token}/{endpoint}"
    req = urllib.request.Request(
        url,
        data=corpo,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("ok"):
                return str(data.get("result", {}).get("message_id", ""))
            print(f"Erro {endpoint} Telegram: {data}")
            return None
    except Exception as erro:
        print(f"Erro {endpoint} Telegram: {erro}")
        return None


def enviar_foto_telegram_suporte(
    conteudo_bytes: bytes,
    nome_arquivo: str,
    legenda: str = "",
    reply_markup: dict | None = None,
):
    return _enviar_multipart_telegram(
        "sendPhoto", "photo", conteudo_bytes, nome_arquivo, legenda, reply_markup, timeout=20
    )


def enviar_video_telegram_suporte(
    conteudo_bytes: bytes,
    nome_arquivo: str,
    legenda: str = "",
    reply_markup: dict | None = None,
):
    return _enviar_multipart_telegram(
        "sendVideo", "video", conteudo_bytes, nome_arquivo, legenda, reply_markup, timeout=45
    )


def enviar_documento_telegram_suporte(
    conteudo_bytes: bytes,
    nome_arquivo: str,
    legenda: str = "",
    reply_markup: dict | None = None,
):
    return _enviar_multipart_telegram(
        "sendDocument", "document", conteudo_bytes, nome_arquivo, legenda, reply_markup, timeout=30
    )
    
def criar_topico_telegram_chamado(chamado_id: int, titulo_usuario: str = "") -> str | None:
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return None

    nome_topico = f"Chamado #{chamado_id:02d}"
    if titulo_usuario:
        nome_topico = f"{nome_topico} • {titulo_usuario[:40]}"

    url = f"https://api.telegram.org/bot{token}/createForumTopic"
    payload = {
        "chat_id": int(chat_id),
        "name": nome_topico,
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("ok"):
                thread_id = data.get("result", {}).get("message_thread_id")
                return str(thread_id) if thread_id is not None else None
            print(f"Erro createForumTopic Telegram: {data}")
            return None
    except Exception as erro:
        print(f"Erro createForumTopic Telegram: {erro}")
        return None
    
def _localizar_sqlite_na_pasta(pasta):
    for raiz, _, arquivos in os.walk(pasta):
        for nome in arquivos:
            if nome.lower().endswith((".db", ".sqlite", ".sqlite3")):
                return os.path.join(raiz, nome)
    return None


def _resposta_erro_migrar(request, mensagem, status=400):
    eh_ajax = (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("accept") or "")
    )
    if eh_ajax:
        return JsonResponse({"sucesso": False, "mensagem": mensagem}, status=status)

    request.session["abrir_modal_migrar_desktop"] = True
    messages.error(request, mensagem)
    return redirect("configuracoes")


@login_required
@require_POST
def migrar_dados_desktop(request):
    eh_ajax = (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("accept") or "")
    )

    if not request.user.is_superuser:
        return _resposta_erro_migrar(
            request,
            "Apenas superusuários podem executar a migração do desktop.",
            status=403,
        )

    senha = (request.POST.get("senha_confirmacao") or "").strip()
    arquivo = request.FILES.get("arquivo_desktop")

    if not senha or not request.user.check_password(senha):
        return _resposta_erro_migrar(
            request,
            "Senha de superusuário inválida.",
            status=400,
        )

    if not arquivo:
        return _resposta_erro_migrar(
            request,
            "Selecione o arquivo do banco de dados (.db, .sqlite3 ou .zip).",
            status=400,
        )

    nome_lower = arquivo.name.lower()
    if not nome_lower.endswith((".db", ".sqlite", ".sqlite3", ".zip")):
        return _resposta_erro_migrar(
            request,
            "Formato não suportado. Escolha um arquivo .db, .sqlite3 ou .zip.",
            status=400,
        )

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            caminho_enviado = os.path.join(tmpdir, os.path.basename(arquivo.name))
            with open(caminho_enviado, "wb") as destino:
                for chunk in arquivo.chunks():
                    destino.write(chunk)

            if nome_lower.endswith(".zip"):
                pasta_extracao = os.path.join(tmpdir, "extraido")
                os.makedirs(pasta_extracao, exist_ok=True)
                with zipfile.ZipFile(caminho_enviado, "r") as zf:
                    for membro in zf.infolist():
                        destino_membro = os.path.realpath(os.path.join(pasta_extracao, membro.filename))
                        if not destino_membro.startswith(os.path.realpath(pasta_extracao) + os.sep):
                            raise ValueError("Caminho inválido dentro do arquivo ZIP.")
                    zf.extractall(pasta_extracao)

                caminho_db = _localizar_sqlite_na_pasta(pasta_extracao)
                if not caminho_db:
                    return _resposta_erro_migrar(
                        request,
                        "Nenhum arquivo .db ou .sqlite3 foi encontrado dentro do .zip.",
                        status=400,
                    )
            else:
                caminho_db = caminho_enviado

            call_command("importar_desktop", caminho_db)

        request.session.pop("abrir_modal_migrar_desktop", None)
        msg_sucesso = "Migração concluída: os dados escolhidos foram somados ao sistema."

        if eh_ajax:
            return JsonResponse({"sucesso": True, "mensagem": msg_sucesso})

        messages.success(request, msg_sucesso)
        return redirect("configuracoes")

    except Exception as exc:
        return _resposta_erro_migrar(
            request,
            f"Erro ao migrar dados do desktop: {exc}",
            status=500,
        )

'''@login_required
def listar_produtos(request):
    
    produtos = Produto.objects.all().order_by("-id")
    
    return render(request, "modais/modal_tabela_produtos.html", {"produtos":produtos})'''