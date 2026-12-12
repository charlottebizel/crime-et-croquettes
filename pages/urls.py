from django.urls import path

from . import views

app_name = "pages"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("legal/", views.legal, name="legal"),
    path("tarifs/", views.tarifs, name="tarifs"),
]
