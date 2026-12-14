from django.contrib.auth.models import User
from core.permissoes import usuario_pode_ver_menus_restritos
from .models import ConfiguracoesSistema, PreferenciasUsuario


def preferencias_usuario(request):
    tema = "escuro"
    tema_conta_identificada = False
    preferencias = None

    if request.user.is_authenticated:
        preferencias = getattr(
            request.user,
            "preferencias",
            None
        )

        # Garante que o registro exista no banco caso seja o primeiro acesso
        if not preferencias:
            preferencias, _ = PreferenciasUsuario.objects.get_or_create(
                usuario=request.user
            )

        tema = preferencias.tema

    else:
        # Recupera o tema da conta informada no login.
        usuario_input = request.POST.get("username", "").strip()

        if usuario_input:
            usuario = User.objects.filter(
                username__iexact=usuario_input
            ).first()

            if not usuario:
                usuario = User.objects.filter(
                    email__iexact=usuario_input
                ).first()

            if usuario:
                preferencias = PreferenciasUsuario.objects.filter(
                    usuario=usuario
                ).first()

                if preferencias:
                    tema = preferencias.tema
                    tema_conta_identificada = True

    return {
        "preferencias": preferencias,
        "tema_usuario": tema,
        "tema_conta_identificada": tema_conta_identificada,
    }


ATALHOS_PADRAO = {
    "dashboard": {"alt": True, "ctrl": False, "shift": False, "key": "h", "label": "Acessar dashboard"},
    "cadastrar_produto": {"alt": True, "ctrl": False, "shift": False, "key": "n", "label": "Cadastrar produto"},
    "estoque": {"alt": True, "ctrl": False, "shift": False, "key": "e", "label": "Acessar estoque"},
    "clientes": {"alt": True, "ctrl": False, "shift": False, "key": "c", "label": "Acessar clientes"},
    "usuarios": {"alt": True, "ctrl": False, "shift": False, "key": "u", "label": "Acessar usuários"},
    "relatorios": {"alt": True, "ctrl": False, "shift": False, "key": "r", "label": "Acessar relatórios"},
    "pesquisa_global": {"alt": False, "ctrl": True, "shift": False, "key": "k", "label": "Pesquisa global"},
    "exibir_atalhos": {"alt": False, "ctrl": True, "shift": False, "key": "/", "label": "Exibir atalhos"},
    "fechar_modal": {"alt": False, "ctrl": False, "shift": False, "key": "Escape", "label": "Fechar janela ou modal"},
}


def atalhos_usuario(request):
    atalhos = {k: v.copy() for k, v in ATALHOS_PADRAO.items()}

    if request.user.is_authenticated:
        pref = getattr(request.user, "preferencias", None)
        if pref and isinstance(pref.atalhos_personalizados, dict):
            for acao, config in pref.atalhos_personalizados.items():
                if acao in atalhos and isinstance(config, dict):
                    atalhos[acao].update(config)

    return {"atalhos_usuario": atalhos}


def configuracoes_globais(request):
    if not request.user.is_authenticated:
        return {}

    config = ConfiguracoesSistema.obter_configuracoes()
    return {
        "tempo_inatividade_minutos": config.tempo_inatividade_sessao or 15,
    }


def permissoes_menu(request):
    pode_ver = usuario_pode_ver_menus_restritos(request.user)
    return {
        "pode_ver_menus_restritos": pode_ver,
        "ocultar_botoes_restritos": not pode_ver,
    }