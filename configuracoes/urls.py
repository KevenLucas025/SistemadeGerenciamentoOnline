
from django.urls import path
from . import views


urlpatterns = [
    path("",views.configuracoes,name="configuracoes"),
    path("atalhos/salvar/", views.salvar_atalhos_usuario, name="salvar_atalhos_usuario"),
    path("enviar-comunicado/", views.enviar_comunicado_sistema, name="enviar_comunicado_sistema"),
    path("sessao/manter-ativa/", views.manter_sessao_ativa, name="manter_sessao_ativa"),
    path("sessao/encerrar/", views.encerrar_sessao_inatividade, name="encerrar_sessao_inatividade"),
    path("manutencao/backup/", views.baixar_backup_sistema, name="baixar_backup_sistema"),
    path("manutencao/restaurar/", views.restaurar_backup_sistema, name="restaurar_backup_sistema"),
    path("manutencao/logs/", views.listar_logs_sistema, name="listar_logs_sistema"),
    path("manutencao/restaurar-backup/", views.restaurar_backup_sistema, name="restaurar_backup_sistema"),
    path("status-saude/", views.status_sistema_saude, name="status_sistema_saude"),
]
