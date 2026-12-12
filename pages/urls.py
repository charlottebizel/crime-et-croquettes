from django.urls import path

from . import views

app_name = "pages"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("tarifs/", views.tarifs, name="tarifs"),
]
