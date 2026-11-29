from django import forms
from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import path
from configuracoes.utils import registrar_notificacao
from .models import Notificacao


class ComunicadoForm(forms.Form):
    titulo = forms.CharField(
        label="Título",
        max_length=120,
        initial="Novidade no sistema",
        widget=forms.TextInput(attrs={"style": "width: 100%; max-width: 500px;"})
    )
    mensagem = forms.CharField(
        label="Mensagem",
        initial="Veja as novas atualizações na página de dashboard. Clique aqui para ir até lá.",
        widget=forms.Textarea(attrs={"rows": 3, "style": "width: 100%; max-width: 500px;"})
    )
    url_destino = forms.ChoiceField(
        label="Página de destino (opcional)",
        required=False,
        choices=[
            ("", "Nenhuma (apenas aviso)"),
            ("/dashboard/", "Dashboard"),
            ("/estoque/", "Estoque"),
            ("/produtos/", "Produtos"),
            ("/clientes/", "Clientes"),
            ("/relatorios/", "Relatórios"),
            ("/configuracoes/", "Configurações"),
        ]
    )
    tipo = forms.ChoiceField(
        label="Categoria",
        choices=[
            ("alteracao", "Alteração importante (respeita preferência do usuário)"),
            ("info", "Comunicado geral (envia para todos)"),
        ]
    )


@admin.register(Notificacao)
class NotificacaoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "destinatario", "tipo", "lida", "criado_em")
    list_filter = ("tipo", "lida", "criado_em")
    search_fields = ("titulo", "mensagem", "destinatario__username")
    change_list_template = "change_list.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "enviar-comunicado/",
                self.admin_site.admin_view(self.enviar_comunicado_view),
                name="notificacoes_enviar_comunicado",
            ),
        ]
        return custom_urls + urls

    def enviar_comunicado_view(self, request):
        if request.method == "POST":
            form = ComunicadoForm(request.POST)
            if form.is_valid():
                registrar_notificacao(
                    tipo=form.cleaned_data["tipo"],
                    titulo=form.cleaned_data["titulo"],
                    mensagem=form.cleaned_data["mensagem"],
                    autor=request.user,
                    url_destino=form.cleaned_data["url_destino"],
                )
                self.message_user(
                    request,
                    "Comunicado enviado com sucesso para os usuários!",
                    messages.SUCCESS
                )
                return redirect("..")
        else:
            form = ComunicadoForm()

        context = {
            **self.admin_site.each_context(request),
            "form": form,
            "title": "Enviar Comunicado Global",
            "opts": self.model._meta,
        }
        return render(request, "enviar_comunicado.html", context)