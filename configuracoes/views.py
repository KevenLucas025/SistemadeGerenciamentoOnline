import gzip
import hashlib
import io
import json
import re
import sys
import time
import django
from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.core import serializers
from django.core.management import call_command
from django.db import connection, models, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import resolve, reverse
from django.urls.exceptions import Resolver404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .context_processors import ATALHOS_PADRAO
from .forms import (
    ConfiguracoesSistemaForm,
    PreferenciasUsuarioForm,
)
from .models import ConfiguracoesSistema, PreferenciasUsuario
from .utils import registrar_notificacao


MODELOS_IGNORAR_BACKUP = {
    "sessions.session",
    "contenttypes.contenttype",
    "auth.permission",
    "admin.logentry",
}

CAMPOS_SISTEMA_SEM_NOTIFICACAO_GLOBAL = {
    "tempo_inatividade_sessao",
    "intervalo_alerta_estoque_valor",
    "intervalo_alerta_estoque_unidade",
}


def _resolver_conflitos_instancia(instancia):
    """
    Remove registros existentes no banco que possuam o mesmo valor em campos
    unique=True / OneToOneField / unique_together, mas com PK diferente do backup.
    """
    Model = instancia.__class__
    pk_atual = instancia.pk

    # 1. Campos individuais com unique=True (inclui OneToOneField)
    for campo in Model._meta.get_fields():
        if (
            getattr(campo, "concrete", False)
            and getattr(campo, "unique", False)
            and not getattr(campo, "primary_key", False)
        ):
            valor = getattr(instancia, campo.attname, None)
            if valor is not None:
                qs = Model.objects.filter(**{campo.attname: valor})
                if pk_atual is not None:
                    qs = qs.exclude(pk=pk_atual)
                qs.delete()

    # 2. Combinações unique_together
    for conjunto in Model._meta.unique_together:
        filtros = {}
        for nome_campo in conjunto:
            campo = Model._meta.get_field(nome_campo)
            filtros[campo.attname] = getattr(instancia, campo.attname, None)

        if all(v is not None for v in filtros.values()):
            qs = Model.objects.filter(**filtros)
            if pk_atual is not None:
                qs = qs.exclude(pk=pk_atual)
            qs.delete()

    # 3. UniqueConstraints modernos sem condição
    for constraint in Model._meta.constraints:
        if isinstance(constraint, models.UniqueConstraint) and constraint.condition is None:
            filtros = {}
            for nome_campo in constraint.fields:
                campo = Model._meta.get_field(nome_campo)
                filtros[campo.attname] = getattr(instancia, campo.attname, None)

            if all(v is not None for v in filtros.values()):
                qs = Model.objects.filter(**filtros)
                if pk_atual is not None:
                    qs = qs.exclude(pk=pk_atual)
                qs.delete()


@login_required
@require_http_methods(["GET", "POST"])
def configuracoes(request):

    preferencias, _ = PreferenciasUsuario.objects.get_or_create(
        usuario=request.user
    )

    configuracoes_sistema = ConfiguracoesSistema.obter_configuracoes()

    if request.method == "POST":

        preferencias_form = PreferenciasUsuarioForm(
            request.POST,
            instance=preferencias,
            prefix="preferencias"
        )

        if request.user.is_staff:

            sistema_form = ConfiguracoesSistemaForm(
                request.POST,
                instance=configuracoes_sistema,
                prefix="sistema"
            )

            sistema_valido = sistema_form.is_valid()

        else:

            sistema_form = ConfiguracoesSistemaForm(
                instance=configuracoes_sistema,
                prefix="sistema"
            )

            sistema_valido = True

        preferencias_validas = preferencias_form.is_valid()

        # =====================================================
        # DIAGNÓSTICO
        # =====================================================

        print("\n========== CONFIGURAÇÕES ==========")

        print(
            "Confirmar saída pessoal:",
            request.POST.get("preferencias-confirmar_saida_produto")
        )

        print(
            "Confirmar saída sistema:",
            request.POST.get("sistema-confirmar_saida_produto")
        )

        print("Preferências válidas:", preferencias_validas)
        print("Erros preferências:", preferencias_form.errors)

        if request.user.is_staff:
            print("Sistema válido:", sistema_valido)
            print("Erros sistema:", sistema_form.errors)

        print("===================================\n")

        # =====================================================
        # SALVAMENTO
        # =====================================================

        if preferencias_validas and sistema_valido:

            campos_sistema_alterados = (
                set(sistema_form.changed_data) if request.user.is_staff else set()
            )
            campos_relevantes_notificacao = (
                campos_sistema_alterados - CAMPOS_SISTEMA_SEM_NOTIFICACAO_GLOBAL
            )
            sistema_alterado = bool(campos_relevantes_notificacao)

            with transaction.atomic():

                preferencias_form.save()

                if request.user.is_staff:
                    sistema_form.save()

            preferencias.refresh_from_db()
            configuracoes_sistema.refresh_from_db()

            # Dispara notificação interna apenas se houver alteração fora dos campos excluídos
            if sistema_alterado:
                registrar_notificacao(
                    tipo="alteracao",
                    titulo="Configurações do sistema atualizadas",
                    mensagem=f"{request.user.username} modificou as configurações gerais do sistema.",
                    autor=request.user,
                    url_destino=reverse("configuracoes"),
                )

            print(
                "Saída de produtos (preferência):",
                preferencias.confirmar_saida_produto
            )

            print(
                "Saída de produtos (sistema):",
                configuracoes_sistema.confirmar_saida_produto
            )

            messages.success(
                request,
                "Configurações salvas com sucesso!"
            )

            return redirect("configuracoes")

    else:

        preferencias_form = PreferenciasUsuarioForm(
            instance=preferencias,
            prefix="preferencias"
        )

        sistema_form = ConfiguracoesSistemaForm(
            instance=configuracoes_sistema,
            prefix="sistema"
        )

    perfil = getattr(request.user, "perfil", None)

    pode_editar_sistema = (
        request.user.is_superuser
        or (
            perfil is not None
            and perfil.acesso.strip().lower() == "administrador"
        )
    )

    abrir_modal_migrar_desktop = request.session.pop("abrir_modal_migrar_desktop", False)

    engine = settings.DATABASES["default"]["ENGINE"].split(".")[-1]
    banco_nome = {
        "sqlite3": "SQLite 3",
        "postgresql": "PostgreSQL",
        "mysql": "MySQL",
    }.get(engine, engine.upper())

    context = {
        "preferencias_form": preferencias_form,
        "sistema_form": sistema_form,
        "configuracoes_sistema": configuracoes_sistema,
        "pode_editar_sistema": pode_editar_sistema,
        "abrir_modal_migrar_desktop": abrir_modal_migrar_desktop,
        "versao_sistema": "v1.0.0",
        "data_atualizacao_sistema": "14/12/2026",
        "versao_python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "versao_django": django.get_version(),
        "banco_dados_info": banco_nome,
    }

    return render(
        request,
        "configuracoes.html",
        context
    )


@login_required
@require_POST
def salvar_atalhos_usuario(request):
    try:
        dados = json.loads(request.body)
        pref, _ = PreferenciasUsuario.objects.get_or_create(usuario=request.user)

        if dados.get("restaurar_padrao"):
            pref.atalhos_personalizados = {}
            pref.save(update_fields=["atalhos_personalizados"])
            return JsonResponse({"sucesso": True, "atalhos": ATALHOS_PADRAO})

        acao = dados.get("acao")
        novo_atalho = dados.get("atalho")

        if acao not in ATALHOS_PADRAO or not isinstance(novo_atalho, dict):
            return JsonResponse({"sucesso": False, "mensagem": "Ação inválida."}, status=400)

        # Valida se a combinação já está em uso por outra ação
        atuais = {k: v.copy() for k, v in ATALHOS_PADRAO.items()}
        for k, v in (pref.atalhos_personalizados or {}).items():
            if k in atuais and isinstance(v, dict):
                atuais[k].update(v)

        for k, v in atuais.items():
            if k != acao and (
                v.get("alt") == novo_atalho.get("alt")
                and v.get("ctrl") == novo_atalho.get("ctrl")
                and v.get("shift") == novo_atalho.get("shift")
                and str(v.get("key", "")).lower() == str(novo_atalho.get("key", "")).lower()
            ):
                return JsonResponse({
                    "sucesso": False,
                    "mensagem": f"Essa combinação já está em uso em '{v.get('label')}'."
                }, status=400)

        atalhos_salvos = pref.atalhos_personalizados or {}
        atalhos_salvos[acao] = {
            "alt": bool(novo_atalho.get("alt")),
            "ctrl": bool(novo_atalho.get("ctrl")),
            "shift": bool(novo_atalho.get("shift")),
            "key": str(novo_atalho.get("key")),
        }

        pref.atalhos_personalizados = atalhos_salvos
        pref.save(update_fields=["atalhos_personalizados"])

        return JsonResponse({"sucesso": True, "mensagem": "Atalho atualizado!"})
    except Exception as e:
        return JsonResponse({"sucesso": False, "mensagem": str(e)}, status=500)


@login_required
@require_POST
def enviar_comunicado_sistema(request):
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({"sucesso": False, "mensagem": "Acesso negado."}, status=403)

    try:
        dados = json.loads(request.body)
        titulo = (dados.get("titulo") or "").strip()
        mensagem = (dados.get("mensagem") or "").strip()
        url_destino = (dados.get("url_destino") or "").strip()
        tipo = dados.get("tipo", "alteracao")

        if not titulo or not mensagem:
            return JsonResponse({"sucesso": False, "mensagem": "Preencha título e mensagem."}, status=400)

        if url_destino:
            if not url_destino.startswith("/"):
                url_destino = f"/{url_destino}"

            caminho_sem_query = url_destino.split("?")[0]
            try:
                resolve(caminho_sem_query)
            except Resolver404:
                return JsonResponse(
                    {"sucesso": False, "mensagem": f"Rota não existente no sistema: {caminho_sem_query}"},
                    status=400
                )

        registrar_notificacao(
            tipo=tipo,
            titulo=titulo,
            mensagem=mensagem,
            autor=request.user,
            url_destino=url_destino,
        )

        return JsonResponse({"sucesso": True, "mensagem": "Comunicado enviado para os usuários!"})
    except Exception as e:
        return JsonResponse({"sucesso": False, "mensagem": str(e)}, status=500)


@login_required
@require_POST
def manter_sessao_ativa(request):
    request.session["ultima_atividade_ts"] = time.time()
    request.session.modified = True
    return JsonResponse({"sucesso": True})


@require_POST
def encerrar_sessao_inatividade(request):
    if request.user.is_authenticated:
        logout(request)
    return JsonResponse({"sucesso": True, "redirect_url": reverse("login")})


@login_required
@require_GET
def listar_logs_sistema(request):
    if not request.user.is_superuser:
        return JsonResponse({"sucesso": False, "mensagem": "Acesso negado."}, status=403)

    logs_qs = LogEntry.objects.select_related("user", "content_type").order_by("-action_time")[:50]

    acoes = {1: "Adição", 2: "Alteração", 3: "Exclusão"}
    logs = []

    for log in logs_qs:
        msg_bruta = (log.change_message or "").strip()

        # Ignora JSON interno do Django (ex: [{"added": {}}]) e mensagens vazias
        if not msg_bruta or msg_bruta.startswith("["):
            detalhe_limpo = ""
        else:
            detalhe_limpo = re.sub(r"\s*\[SHA256:[a-f0-9]+\]", "", msg_bruta).strip()

        logs.append({
            "id": log.id,
            "usuario": log.user.username if log.user else "Sistema",
            "acao": acoes.get(log.action_flag, "Ação"),
            "objeto": f"{log.content_type} — {log.object_repr}",
            "detalhe": detalhe_limpo,
            "data": timezone.localtime(log.action_time).strftime("%d/%m/%Y %H:%M:%S"),
        })

    return JsonResponse({"sucesso": True, "logs": logs})


@login_required
@require_GET
def baixar_backup_sistema(request):
    if not request.user.is_superuser:
        return HttpResponse("Acesso negado.", status=403)

    buffer_texto = io.StringIO()
    call_command(
        "dumpdata",
        exclude=[
            "contenttypes",
            "auth.permission",
            "sessions.session",
            "admin.logentry",
        ],
        indent=2,
        stdout=buffer_texto,
    )

    dados_comprimidos = gzip.compress(buffer_texto.getvalue().encode("utf-8"))
    timestamp = timezone.localtime().strftime("%Y%m%d_%H%M%S")
    nome_arquivo = f"backup_sistema_{timestamp}.json.gz"

    response = HttpResponse(dados_comprimidos, content_type="application/gzip")
    response["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'
    return response


@login_required
@require_POST
def restaurar_backup_sistema(request):
    if not request.user.is_superuser:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Apenas superusuários podem restaurar backups do sistema."
        }, status=403)

    senha = request.POST.get("senha", "").strip()
    arquivo = request.FILES.get("arquivo_backup")

    if not senha:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Informe sua senha de superusuário para confirmar."
        }, status=400)

    if not request.user.check_password(senha):
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Senha incorreta. A restauração foi cancelada."
        }, status=403)

    if not arquivo:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Selecione um arquivo de backup (.json ou .json.gz)."
        }, status=400)

    nome_arquivo = arquivo.name.lower()
    if not (nome_arquivo.endswith(".json") or nome_arquivo.endswith(".json.gz")):
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Formato inválido. Envie apenas arquivos .json ou .json.gz."
        }, status=400)

    try:
        conteudo_bruto = arquivo.read()

        # Gera assinatura única do arquivo para impedir reimportação duplicada
        hash_arquivo = hashlib.sha256(conteudo_bruto).hexdigest()
        marcador_hash = f"[SHA256:{hash_arquivo}]"

        ja_restaurado = LogEntry.objects.filter(
            change_message__contains=marcador_hash
        ).exists()

        if ja_restaurado:
            return JsonResponse({
                "sucesso": False,
                "mensagem": (
                    "Este arquivo de backup já foi importado e restaurado anteriormente. "
                    "Gere um novo backup caso precise realizar uma nova restauração."
                )
            }, status=400)

        if nome_arquivo.endswith(".json.gz"):
            conteudo_json_bytes = gzip.decompress(conteudo_bruto)
        else:
            conteudo_json_bytes = conteudo_bruto

        dados_parsed = json.loads(conteudo_json_bytes.decode("utf-8"))
        if not isinstance(dados_parsed, list) or len(dados_parsed) == 0:
            return JsonResponse({
                "sucesso": False,
                "mensagem": "O arquivo de backup está vazio ou fora do padrão do sistema."
            }, status=400)

        registros_filtrados = [
            item for item in dados_parsed
            if item.get("model", "").lower() not in MODELOS_IGNORAR_BACKUP
        ]

        if not registros_filtrados:
            return JsonResponse({
                "sucesso": False,
                "mensagem": "Nenhum registro restaurável encontrado no arquivo."
            }, status=400)

        json_filtrado = json.dumps(registros_filtrados, ensure_ascii=False)

        with transaction.atomic():
            with connection.constraint_checks_disabled():
                objetos = list(
                    serializers.deserialize(
                        "json",
                        json_filtrado,
                        ignorenonexistent=True
                    )
                )

                for obj_deserializado in objetos:
                    _resolver_conflitos_instancia(obj_deserializado.object)
                    obj_deserializado.save()

            connection.check_constraints()

            # Sincroniza sequências de PK (necessário no PostgreSQL / Render)
            apps_restaurados = sorted({
                item["model"].split(".")[0]
                for item in registros_filtrados
                if "." in item.get("model", "")
            })
            if apps_restaurados:
                sql_out = io.StringIO()
                call_command("sqlsequencereset", *apps_restaurados, stdout=sql_out, verbosity=0)
                sql_cmds = sql_out.getvalue().strip()
                if sql_cmds:
                    with connection.cursor() as cursor:
                        cursor.execute(sql_cmds)

            LogEntry.objects.log_action(
                user_id=request.user.id,
                content_type_id=ContentType.objects.get_for_model(request.user).pk,
                object_id=request.user.pk,
                object_repr=f"Backup: {arquivo.name}",
                action_flag=CHANGE,
                change_message=(
                    f"Restauração de backup ({len(objetos)} registros) executada. "
                    f"{marcador_hash}"
                )
            )

        return JsonResponse({
            "sucesso": True,
            "mensagem": f"Backup restaurado com sucesso! ({len(objetos)} registros processados)."
        })

    except (gzip.BadGzipFile, UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({
            "sucesso": False,
            "mensagem": "O arquivo enviado está corrompido ou não é um backup JSON válido."
        }, status=400)

    except Exception as erro:
        return JsonResponse({
            "sucesso": False,
            "mensagem": f"Falha ao restaurar backup: {str(erro)}"
        }, status=500)


@require_GET
def status_sistema_saude(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        return JsonResponse({
            "status": "operacional",
            "texto": "Operacional",
            "detalhe": "Servidor e banco de dados respondendo normalmente."
        })
    except Exception:
        return JsonResponse({
            "status": "degradado",
            "texto": "Instável (Falha no banco)",
            "detalhe": "O servidor está ativo, mas houve falha na conexão com o banco de dados."
        }, status=503)