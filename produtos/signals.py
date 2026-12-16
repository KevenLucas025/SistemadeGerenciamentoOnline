from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from configuracoes.models import ConfiguracoesSistema
from notificacoes.models import Notificacao
from .models import Produto


@receiver(pre_save, sender=Produto)
def guardar_quantidade_anterior(sender, instance, **kwargs):
    if instance.pk:
        anterior = (
            Produto.objects.filter(pk=instance.pk)
            .values_list("quantidade", flat=True)
            .first()
        )
        instance._quantidade_anterior = anterior
    else:
        instance._quantidade_anterior = None


@receiver(post_save, sender=Produto)
def notificar_estoque_baixo_signal(sender, instance, created, **kwargs):
    if getattr(instance, "_silenciar_notificacao_estoque_baixo", False):
        return

    config = ConfiguracoesSistema.obter_configuracoes()
    if not config.alertar_estoque_baixo:
        return

    limite = config.quantidade_minima_estoque
    qtd_atual = instance.quantidade
    qtd_anterior = getattr(instance, "_quantidade_anterior", None)

    reduziu_ou_novo = created or (qtd_anterior is not None and qtd_atual < qtd_anterior)

    # Ignora produtos zerados (que foram totalmente para a tabela de saída)
    if reduziu_ou_novo and 0 < qtd_atual <= limite:
        mensagem = f"Estoque baixo: '{instance.nome}' está com {qtd_atual} unidade(s) (mínimo: {limite})."

        # 1. Salva no banco apenas para usuários ativos com a preferência habilitada
        usuarios = User.objects.filter(is_active=True).select_related("preferencias")

        for usuario in usuarios:
            pref = getattr(usuario, "preferencias", None)
            if pref and not pref.notificar_estoque_baixo:
                continue

            Notificacao.objects.create(
                usuario=usuario,
                mensagem=mensagem,
                tipo="alerta",
            )

        # 2. Dispara uma única vez no grupo do seu NotificacaoConsumer
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                "notificacoes_sistema",
                {
                    "type": "notificacao",
                    "mensagem": mensagem,
                    "usuario_id": 0,  # 0 garante que não seja ignorado por quem fez a baixa
                },
            )