PERFIS_GERENCIAIS = {"administrador", "gerente"}
PERFIS_RESTRITOS = {"assistente", "analista", "usuário", "usuario"}


def obter_perfil_acesso_normalizado(user):
    if not user or not getattr(user, "is_authenticated", False):
        return ""
    if getattr(user, "is_superuser", False):
        return "superusuario"
    perfil = getattr(user, "perfil", None)
    acesso = getattr(perfil, "acesso", "") or ""
    return acesso.strip().lower()


def usuario_pode_ver_menus_restritos(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True

    perfil_nome = obter_perfil_acesso_normalizado(user)
    if perfil_nome in PERFIS_GERENCIAIS:
        return True
    if perfil_nome in PERFIS_RESTRITOS:
        return False

    return False