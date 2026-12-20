

import base64
import logging

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


logger = logging.getLogger(__name__)


class GmailAPIEmailBackend(BaseEmailBackend):

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.service = None

    def _get_service(self):

        if self.service:
            return self.service

        client_id = settings.GOOGLE_CLIENT_ID
        client_secret = settings.GOOGLE_CLIENT_SECRET
        refresh_token = settings.GOOGLE_REFRESH_TOKEN
        token_uri = settings.GOOGLE_TOKEN_URI

        if not all([
            client_id,
            client_secret,
            refresh_token,
            token_uri,
        ]):
            raise ValueError(
                "Credenciais da Gmail API incompletas. "
                "Verifique as variáveis de ambiente."
            )

        credenciais = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri=token_uri,
            client_id=client_id,
            client_secret=client_secret,
            scopes=["https://www.googleapis.com/auth/gmail.send"],
        )

        # Renova o token de acesso utilizando o Refresh Token
        credenciais.refresh(Request())

        self.service = build(
            "gmail",
            "v1",
            credentials=credenciais,
            cache_discovery=False,
        )

        return self.service

    def send_messages(self, email_messages):

        if not email_messages:
            return 0

        enviados = 0

        try:
            service = self._get_service()

            for email_message in email_messages:

                try:
                    # Garante que exista um remetente
                    if not email_message.from_email:
                        email_message.from_email = (
                            settings.DEFAULT_FROM_EMAIL
                        )

                    # Converte a mensagem para formato MIME
                    mensagem = email_message.message()

                    mensagem_bytes = mensagem.as_bytes(
                        linesep="\r\n"
                    )

                    # Codifica no formato aceito pela Gmail API
                    mensagem_codificada = base64.urlsafe_b64encode(
                        mensagem_bytes
                    ).decode("utf-8")

                    # Envia pela Gmail API
                    service.users().messages().send(
                        userId="me",
                        body={
                            "raw": mensagem_codificada
                        },
                    ).execute()

                    enviados += 1

                    logger.info(
                        "E-mail enviado com sucesso pela Gmail API."
                    )

                except Exception:
                    logger.exception(
                        "Erro ao enviar e-mail pela Gmail API."
                    )

                    if not self.fail_silently:
                        raise

        except Exception:
            logger.exception(
                "Erro ao inicializar o backend da Gmail API."
            )

            if not self.fail_silently:
                raise

        return enviados
