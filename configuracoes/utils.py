from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.models import User
from .models import PreferenciasUsuario
from notificacoes.models import Notificacao


def registrar_notificacao(tipo, titulo, mensagem, autor=None, url_destino=""):
    """
    Cria notificações individuais e dispara no WebSocket ('notificacoes_sistema')
    para todos os usuários ativos, incluindo o próprio autor da ação.
    Quando tipo == 'alteracao', respeita o switch 'notificar_alteracoes' de cada usuário.
    """
    usuarios = User.objects.filter(is_active=True)

    destinatarios_ids = []
    notificacoes_criar = []

    for usuario in usuarios:
        if tipo == "alteracao":
            pref, _ = PreferenciasUsuario.objects.get_or_create(usuario=usuario)
            if not pref.notificar_alteracoes:
                continue

        destinatarios_ids.append(usuario.id)
        notificacoes_criar.append(
            Notificacao(
                destinatario=usuario,
                tipo=tipo,
                titulo=titulo,
                mensagem=mensagem,
                url_destino=url_destino,
            )
        )

    if not notificacoes_criar:
        return

    Notificacao.objects.bulk_create(notificacoes_criar)

    channel_layer = get_channel_layer()
    if channel_layer:
        async_to_sync(channel_layer.group_send)(
            "notificacoes_sistema",
            {
                "type": "notificacao",
                "usuario_id": autor.id if getattr(autor, "is_authenticated", False) else None,
                "destinatarios_ids": destinatarios_ids,
                "tipo": tipo,
                "titulo": titulo,
                "mensagem": mensagem,
                "url_destino": url_destino,
            }
        )