from django.contrib import admin

from .models import AppelIA, ModeErreurIA


@admin.register(AppelIA)
class AppelIAAdmin(admin.ModelAdmin):
    """Journal en lecture seule : on ne modifie pas l'historique des coûts."""

    list_display = (
        "cree_le",
        "type",
        "modele",
        "utilisateur",
        "jetons_entree",
        "jetons_sortie",
        "cout_usd",
        "duree_ms",
        "succes",
        "erreur_type",
    )
    list_filter = ("type", "succes", "erreur_type", "modele")
    date_hierarchy = "cree_le"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(ModeErreurIA)
class ModeErreurIAAdmin(admin.ModelAdmin):
    """Réglage unique (O5) : l'admin choisit l'erreur à simuler pour la démo.

    L'admin Django est réservé à is_staff : un joueur ne peut pas le changer.
    """

    list_display = ("mode", "modifie_le")

    def has_add_permission(self, request):
        # Une seule ligne : on peut la créer si elle n'existe pas encore.
        return not ModeErreurIA.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
