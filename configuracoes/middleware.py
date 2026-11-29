import time
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect
from .models import ConfiguracoesSistema


class ControleInatividadeMiddleware:
    PREFIXOS_IGNORADOS = (
        "/static/",
        "/media/",
        "/ws/",
        "/admin/",
        "/login/",
        "/logout/",
    )

    ROTAS_PASSIVAS = (
        "/sessao/verificar/",
        "/atualizar-presenca/",
        "/notificacoes/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.path.startswith(self.PREFIXOS_IGNORADOS):
            agora = time.time()
            ultima_atividade = request.session.get("ultima_atividade_ts")

            config = ConfiguracoesSistema.obter_configuracoes()
            minutos = config.tempo_inatividade_sessao or 15
            limite_segundos = (minutos * 60) + 35

            if ultima_atividade and (agora - ultima_atividade) > limite_segundos:
                logout(request)
                if (
                    request.headers.get("X-Requested-With") == "XMLHttpRequest"
                    or request.content_type == "application/json"
                    or any(rota in request.path for rota in self.ROTAS_PASSIVAS)
                ):
                    return JsonResponse({"sessao_expirada": True}, status=401)
                return redirect("login")

            if not any(rota in request.path for rota in self.ROTAS_PASSIVAS):
                request.session["ultima_atividade_ts"] = agora

        return self.get_response(request)