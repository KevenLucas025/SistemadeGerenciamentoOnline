from channels.generic.websocket import AsyncWebsocketConsumer
import json


class NotificacaoConsumer(AsyncWebsocketConsumer):

    async def connect(self):

        self.room_group_name = "notificacoes_sistema"

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        print(
            f"[WS] CONECTADO | "
            f"Usuário: {self.scope['user']} | "
            f"ID: {self.scope['user'].id} | "
            f"Autenticado: {self.scope['user'].is_authenticated}"
        )


    async def disconnect(self, close_code):

        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

        print("[WS] DESCONECTADO")


    async def notificacao(self, event):

        usuario_conectado = self.scope["user"]
        destinatarios_ids = event.get("destinatarios_ids")

        if not usuario_conectado.is_authenticated:
            return

        # Se a lista de destinatários foi enviada, entrega apenas a quem está nela
        # (isso já inclui o próprio autor e respeita quem desativou 'notificar_alteracoes')
        if destinatarios_ids is not None and usuario_conectado.id not in destinatarios_ids:
            print(
                f"[WS] IGNORADO | "
                f"Usuário {usuario_conectado.username} não está na lista de destinatários."
            )
            return

        print(
            f"[WS] ENVIANDO NOTIFICAÇÃO PARA: "
            f"{usuario_conectado.username}"
        )

        await self.send(
            text_data=json.dumps({
                "tipo": "notificacao",
                "categoria": event.get("tipo", "info"),
                "titulo": event.get("titulo", "Notificação do sistema"),
                "mensagem": event["mensagem"],
                "url_destino": event.get("url_destino", ""),
            })
        )