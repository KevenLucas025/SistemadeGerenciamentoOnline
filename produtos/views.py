from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from configuracoes.models import ConfiguracoesSistema
from .models import Produto  # Ajuste para o nome do seu model e campo de quantidade


@login_required
def verificar_estoque_baixo(request):
    config = ConfiguracoesSistema.obter_configuracoes()

    if not config.alertar_estoque_baixo:
        return JsonResponse({"ativo": False, "total": 0})

    pref = getattr(request.user, "preferencias", None)
    if pref and not pref.notificar_estoque_baixo:
        return JsonResponse({"ativo": False, "total": 0})

    limite = config.quantidade_minima_estoque

    # Filtra apenas produtos que ainda possuem saldo em estoque (> 0) e estão <= limite
    produtos_baixos = Produto.objects.filter(
        quantidade__gt=0,
        quantidade__lte=limite
    ).order_by("quantidade", "nome")

    total = produtos_baixos.count()

    if total == 0:
        return JsonResponse({"ativo": True, "total": 0})

    itens = []
    if total <= 5:
        itens = [
            {"id": p.id, "nome": p.nome, "quantidade": p.quantidade}
            for p in produtos_baixos
        ]

    return JsonResponse({
        "ativo": True,
        "limite": limite,
        "total": total,
        "agrupado": total > 5,
        "produtos": itens,
    })