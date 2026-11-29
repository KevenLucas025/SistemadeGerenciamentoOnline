from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse,HttpResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from .models import Notificacao
from configuracoes.models import PreferenciasUsuario




@login_required
@require_GET
def listar_notificacoes(request):
    pref, _ = PreferenciasUsuario.objects.get_or_create(usuario=request.user)
    limite = timezone.now() - timedelta(days=30)

    notificacoes = Notificacao.objects.filter(
        destinatario=request.user,
        criado_em__gte=limite
    ).order_by("-criado_em")

    quantidade_nao_lidas = notificacoes.filter(lida=False).count()

    dados = [
        {
            "id": n.id,
            "tipo": n.tipo,
            "titulo": n.titulo,
            "mensagem": n.mensagem,
            "url_destino": n.url_destino or "",
            "lida": n.lida,
            "criado_em": timezone.localtime(n.criado_em).strftime("%d/%m/%Y %H:%M"),
        }
        for n in notificacoes
    ]
    for notificacao in notificacoes:
        dados.append({
            "id": notificacao.id,
            "titulo": notificacao.titulo or "Notificação do sistema",
            "mensagem": notificacao.mensagem,
            "tipo": notificacao.tipo,
            "url_destino": notificacao.url_destino,
            "lida": notificacao.lida,
            "criado_em": (
                timezone.localtime(notificacao.criado_em).strftime("%d/%m/%Y %H:%M")
                if notificacao.criado_em
                else "-"
            ),
        })

    return JsonResponse({
        "sucesso": True,
        "som_ativo": pref.notificacoes_sonoras,
        "quantidade_nao_lidas": quantidade_nao_lidas,
        "notificacoes": dados,
    })


@login_required
@require_POST
def marcar_como_lida(request, notificacao_id):
    try:
        notificacao = Notificacao.objects.get(
            id=notificacao_id,
            destinatario=request.user
        )

        notificacao.lida = True
        notificacao.save(update_fields=["lida"])

        return JsonResponse({"sucesso": True})

    except Notificacao.DoesNotExist:
        return JsonResponse({
            "sucesso": False,
            "mensagem": "Notificação não encontrada."
        }, status=404)


@login_required
@require_POST
def marcar_todas_lidas(request):
    """Marca todas as notificações pendentes do usuário logado como lidas."""
    Notificacao.objects.filter(
        destinatario=request.user,
        lida=False
    ).update(lida=True)

    return JsonResponse({
        "sucesso": True,
        "mensagem": "Todas as notificações foram marcadas como lidas."
    })


@login_required
@require_GET
def historico_notificacoes(request):
    """Retorna todo o histórico de notificações do usuário logado."""
    notificacoes = Notificacao.objects.filter(
        destinatario=request.user
    ).order_by("-criado_em")[:100]

    dados = [
        {
            "id": n.id,
            "tipo": n.tipo,
            "titulo": n.titulo,
            "mensagem": n.mensagem,
            "url_destino": n.url_destino or "",
            "lida": n.lida,
            "criado_em": timezone.localtime(n.criado_em).strftime("%d/%m/%Y %H:%M"),
        }
        for n in notificacoes
    ]
    for notificacao in notificacoes:
        dados.append({
            "id": notificacao.id,
            "mensagem": notificacao.mensagem,
            "tipo": getattr(notificacao, "tipo", "info"),
            "lida": notificacao.lida,
            "criado_em": (
                timezone.localtime(notificacao.criado_em).strftime("%d/%m/%Y %H:%M")
                if notificacao.criado_em
                else "-"
            ),
        })

    return JsonResponse({
        "sucesso": True,
        "notificacoes": dados,
    })
    
    
