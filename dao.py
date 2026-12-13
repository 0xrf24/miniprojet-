"""Interface commune aux deux bases et exceptions d'accès aux données."""
from abc import ABC, abstractmethod


class DaoError(Exception):
    """Erreur d'accès aux données."""


class BaseInaccessibleError(DaoError):
    """La base ne peut pas être ouverte."""


class EmailDejaUtiliseError(DaoError):
    """Un client possède déjà cet email."""


class BoutiqueDao(ABC):
    """Méthodes que sqlite_dao et mysql_dao doivent fournir."""

    @abstractmethod
    def ajouter_produit(self, produit):
        """Enregistre le produit, renseigne son id et le retourne."""

    @abstractmethod
    def lister_produits(self):
        """Retourne la liste des produits, triée par id."""

    @abstractmethod
    def modifier_prix(self, produit_id, prix):
        """Retourne True si le produit existe, sinon False."""

    @abstractmethod
    def ajouter_client(self, client):
        """Enregistre le client, renseigne son id et le retourne."""

    @abstractmethod
    def lister_clients(self):
        """Retourne la liste des clients, triée par id."""

    @abstractmethod
    def rechercher_client_par_email(self, email):
        """Retourne le Client correspondant, ou None."""

    @abstractmethod
    def fermer(self):
        """Ferme la connexion."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.fermer()
        return False
