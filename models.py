"""Étape 1 : classes métier Produit et Client."""
import math
import re

PRIX_MAX = 99_999_999.99  # limite de DECIMAL(10, 2)
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def valider_nom(nom):
    if not isinstance(nom, str) or not nom.strip():
        raise ValueError("Le nom est obligatoire.")
    nom = nom.strip()
    if len(nom) > 100:
        raise ValueError("Le nom dépasse 100 caractères.")
    return nom


def valider_prix(prix):
    if isinstance(prix, bool) or not isinstance(prix, (int, float)):
        raise ValueError("Le prix doit être un nombre.")
    if not math.isfinite(prix) or not 0 <= prix <= PRIX_MAX:
        raise ValueError(f"Le prix doit être compris entre 0 et {PRIX_MAX}.")
    return round(float(prix), 2)


def normaliser_email(email):
    if not isinstance(email, str):
        raise ValueError("Email invalide.")
    email = email.strip().lower()
    if len(email) > 255 or not _EMAIL.match(email):
        raise ValueError("Email invalide.")
    return email


class Produit:
    """Un produit de la boutique. id vaut None tant qu'il n'est pas enregistré."""

    def __init__(self, nom, prix, id=None):
        self.id = id
        self.nom = valider_nom(nom)
        self.prix = valider_prix(prix)

    def __str__(self):
        return f"Produit #{self.id} : {self.nom} - {self.prix:.2f} €"


class Client:
    """Un client de la boutique, identifié aussi par son email unique."""

    def __init__(self, nom, email, id=None):
        self.id = id
        self.nom = valider_nom(nom)
        self.email = normaliser_email(email)

    def __str__(self):
        return f"Client #{self.id} : {self.nom} <{self.email}>"
