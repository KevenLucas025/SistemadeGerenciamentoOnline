import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse,HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse, resolve
from django.urls.exceptions import Resolver404
from django.views.decorators.http import require_http_methods, require_POST
from django.contrib.auth import logout
import time
import os
import tempfile
import gzip
import io
from django.core.management import call_command
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.contrib.admin.models import LogEntry

from .context_processors import ATALHOS_PADRAO
from .forms import (
    PreferenciasUsuarioForm,
    ConfiguracoesSistemaForm,
)
from .models import PreferenciasUsuario, ConfiguracoesSistema
from .utils import registrar_notificacao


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

            sistema_alterado = request.user.is_staff and sistema_form.has_changed()

            with transaction.atomic():

                preferencias_form.save()

                if request.user.is_staff:
                    sistema_form.save()

            preferencias.refresh_from_db()
            configuracoes_sistema.refresh_from_db()

            # Dispara notificação interna se houver alteração nas regras globais do sistema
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

    context = {
        "preferencias_form": preferencias_form,
        "sistema_form": sistema_form,
        "configuracoes_sistema": configuracoes_sistema,
        "pode_editar_sistema": request.user.is_staff,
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
    logs = [
        {
            "id": log.id,
            "usuario": log.user.username if log.user else "Sistema",
            "acao": acoes.get(log.action_flag, "Ação"),
            "objeto": f"{log.content_type} — {log.object_repr}",
            "detalhe": log.change_message or "-",
            "data": timezone.localtime(log.action_time).strftime("%d/%m/%Y %H:%M:%S"),
        }
        for log in logs_qs
    ]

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
        return JsonResponse({"sucesso": False, "mensagem": "Acesso negado."}, status=403)

    senha = request.POST.get("senha", "")
    if not request.user.check_password(senha):
        return JsonResponse({"sucesso": False, "mensagem": "Senha incorreta."}, status=400)

    arquivo = request.FILES.get("arquivo")
    if not arquivo:
        return JsonResponse({"sucesso": False, "mensagem": "Selecione um arquivo de backup."}, status=400)

    try:
        conteudo_bytes = arquivo.read()
        if arquivo.name.endswith(".gz"):
            conteudo_texto = gzip.decompress(conteudo_bytes).decode("utf-8")
        else:
            conteudo_texto = conteudo_bytes.decode("utf-8")

        dados = json.loads(conteudo_texto)
        if not isinstance(dados, list) or (dados and "model" not in dados[0]):
            return JsonResponse({"sucesso": False, "mensagem": "Formato de backup inválido."}, status=400)

        # Usa arquivo temporário do sistema operacional (removido logo após o loaddata)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8", delete=False) as tmp:
            tmp.write(conteudo_texto)
            caminho_tmp = tmp.name

        try:
            call_command("loaddata", caminho_tmp, verbosity=0)
        finally:
            if os.path.exists(caminho_tmp):
                os.remove(caminho_tmp)

        return JsonResponse({
            "sucesso": True,
            "mensagem": f"Backup restaurado com sucesso ({len(dados)} registros processados)."
        })
    except Exception as exc:
        return JsonResponse({"sucesso": False, "mensagem": f"Falha ao restaurar backup: {exc}"}, status=400)