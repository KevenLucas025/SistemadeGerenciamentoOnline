from django.urls import path
from . import views



urlpatterns = [
    
    path("verificar-estoque-baixo/", views.verificar_estoque_baixo, name="verificar_estoque_baixo"),
]