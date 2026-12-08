import uuid

from django.conf import settings
from django.db import models


class AvaliacaoAssistenteIA(models.Model):

    AVALIACAO_CHOICES = [
        ("positiva", "Positiva"),
        ("negativa", "Negativa"),
    ]

    id = models.BigAutoField(primary_key=True)

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="avaliacoes_assistente_ia",
    )

    resposta_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
    )

    pergunta = models.TextField(
        blank=True,
        default="",
    )

    resposta = models.TextField(
        blank=True,
        default="",
    )

    avaliacao = models.CharField(
        max_length=10,
        choices=AVALIACAO_CHOICES,
    )

    criada_em = models.DateTimeField(
        auto_now_add=True,
    )

    atualizada_em = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Avaliação do Assistente IA"
        verbose_name_plural = "Avaliações do Assistente IA"

        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "resposta_id"],
                name="unique_avaliacao_usuario_resposta",
            ),
        ]

        ordering = ["-criada_em"]

    def __str__(self):
        return (
            f"{self.usuario} - "
            f"{self.get_avaliacao_display()} - "
            f"{self.criada_em:%d/%m/%Y %H:%M}"
        )
        
class ChamadoSuporte(models.Model):

    STATUS_CHOICES = [
        ("aberto", "Aberto"),
        ("em_atendimento", "Em atendimento"),
        ("encerrado", "Encerrado"),
    ]

    id = models.BigAutoField(primary_key=True)

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chamados_suporte",
    )
    
    telegram_thread_id = models.CharField(
        max_length=50,
        blank=True,
        null=True,
    )

    pagina_origem = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="aberto",
        db_index=True,
    )

    criado_em = models.DateTimeField(
        auto_now_add=True,
    )

    atualizado_em = models.DateTimeField(
        auto_now=True,
    )

    encerrado_em = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Chamado de Suporte"
        verbose_name_plural = "Chamados de Suporte"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"Chamado #{self.id} - {self.usuario} ({self.get_status_display()})"


class MensagemSuporte(models.Model):

    REMETENTE_CHOICES = [
        ("usuario", "Usuário"),
        ("atendente", "Atendente"),
        ("sistema", "Sistema"),
    ]

    id = models.BigAutoField(primary_key=True)

    chamado = models.ForeignKey(
        ChamadoSuporte,
        on_delete=models.CASCADE,
        related_name="mensagens",
    )

    remetente = models.CharField(
        max_length=15,
        choices=REMETENTE_CHOICES,
    )

    conteudo = models.TextField()

    # Guarda o ID oficial da mensagem no WhatsApp (wamid...)
    # para vincular quando você arrastar e responder no celular
    whatsapp_message_id = models.CharField(
        max_length=120,
        blank=True,
        null=True,
        db_index=True,
    )

    enviada_em = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        verbose_name = "Mensagem de Suporte"
        verbose_name_plural = "Mensagens de Suporte"
        ordering = ["enviada_em"]

    def __str__(self):
        return f"[Chamado #{self.chamado_id}] {self.get_remetente_display()}: {self.conteudo[:40]}"