"""Erreurs métier partagées par tous les contrôleurs."""


class NotFound(LookupError):
    """Aucun enregistrement avec cet identifiant."""
