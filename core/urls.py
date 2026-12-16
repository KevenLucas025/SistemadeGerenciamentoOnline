from django.urls import include, path
from usuarios.views import atualizar_tabela_usuarios_status

from . import views

urlpatterns = [
    path("inicio/", views.pagina_inicial_usuario, name="pagina_inicial"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("produtos/", views.cadastrar_produtos, name="produtos"),
    path("cadastrar_usuarios/", views.cadastrar_usuarios, name="cadastrar_usuarios"),
    path("clientes/", views.clientes, name="clientes"),
    path("relatorios/", include("relatorios.urls")),

    # PRODUTOS
    path("produtos/apagar/<int:id>/", views.apagar_produto, name="apagar_produto"),
    path("produtos/atualizar/<int:id>/", views.atualizar_produto, name="atualizar_produto"),
    path("produtos/atualizar-tabela/", views.atualizar_tabela_produtos, name="atualizar_tabela_produtos"),
    path("produtos/duplicar/<int:id>/", views.duplicar_produto, name="duplicar_produto"),

    # ESTOQUE
    path("estoque/", include("estoque.urls")),

    # USUÁRIOS (Rotas específicas primeiro)
    path("usuarios/cadastrar/", views.cadastrar_usuario, name="cadastrar_usuario"),
    path("usuarios/atualizar/<int:usuario_id>/", views.atualizar_usuario, name="atualizar_usuario"),
    path("usuarios/atualizar-tabela/", views.atualizar_tabela_usuarios, name="atualizar_tabela_usuarios"),
    path("usuarios/atualizar-status/", atualizar_tabela_usuarios_status, name="atualizar_tabela_usuarios_status"),
    path("usuarios/verificar-username/", views.verificar_username, name="verificar_username"),
    path("usuarios/apagar/<int:usuario_id>/", views.apagar_usuario, name="apagar_usuario"),
    path("usuarios/<int:usuario_id>/", views.obter_usuario, name="obter_usuario"),
    path("usuarios/", views.usuarios, name="usuarios"),

    # USUÁRIOS (OBRIGATÓRIO PARA ENCONTRAR O GERAR SAIDA)
    path("usuarios/", include("usuarios.urls")),

    path("produtos/", include("produtos.urls")),

    # ADM USUÁRIOS
    path("adm_usuarios/", include("adm_usuarios.urls")),

    # CLIENTES
    path("clientes/cadastrar/", views.cadastrar_cliente, name="cadastrar_cliente"),
    path("clientes/editar/<int:cliente_id>/", views.editar_cliente, name="editar_cliente"),
    path("clientes/excluir/<int:cliente_id>/", views.excluir_cliente, name="excluir_cliente"),
    path("clientes/", include("clientes.urls")),

    path("api/chat-ia/", views.chat_ia, name="chat_ia"),
    path("api/chat-ia/avaliar/", views.avaliar_assistente_ia, name="avaliar_assistente_ia"),

    # CADASTRO EM MASSA (Rotas específicas antes do include)
    path(
        "cadastrar_produtos_massa/iniciar/",
        views.iniciar_cadastro_produtos_massa,
        name="iniciar_cadastro_produtos_massa",
    ),
    path(
        "cadastrar_produtos_massa/item/",
        views.processar_cadastro_produto_massa_item,
        name="processar_cadastro_produto_massa_item",
    ),
    path("cadastrar_produtos_massa/", include("cadastrar_produtos_massa.urls")),

    path(
        "cadastrar_usuarios_massa/iniciar/",
        views.iniciar_cadastro_usuarios_massa,
        name="iniciar_cadastro_usuarios_massa",
    ),
    path(
        "cadastrar_usuarios_massa/item/",
        views.processar_cadastro_usuario_massa_item,
        name="processar_cadastro_usuario_massa_item",
    ),
    path("cadastrar_usuarios_massa/", include("cadastrar_usuarios_massa.urls")),

    path("configuracoes/", include("configuracoes.urls")),

    path("api/suporte/enviar/", views.suporte_enviar, name="suporte_enviar"),
    path("api/suporte/mensagens/", views.suporte_mensagens, name="suporte_mensagens"),
    path("api/suporte/encerrar/", views.suporte_encerrar, name="suporte_encerrar"),
    path("api/telegram/webhook/", views.telegram_webhook, name="telegram_webhook"),
    path("migrar-dados-desktop/", views.migrar_dados_desktop, name="migrar_dados_desktop"),
]