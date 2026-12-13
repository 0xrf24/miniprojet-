"""Étape 2 : accès aux données avec SQLite."""
import sqlite3
from contextlib import contextmanager

from dao import BaseInaccessibleError, BoutiqueDao, DaoError, EmailDejaUtiliseError
from models import Client, Produit, normaliser_email, valider_prix

SCHEMA = """
CREATE TABLE IF NOT EXISTS produits (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    nom  TEXT NOT NULL,
    prix REAL NOT NULL CHECK (prix >= 0)
);
CREATE TABLE IF NOT EXISTS clients (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nom   TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);
"""


class SqliteDao(BoutiqueDao):
    def __init__(self, chemin="boutique.db"):
        connexion = None
        try:
            connexion = sqlite3.connect(chemin)
            connexion.executescript(SCHEMA)
        except sqlite3.Error as erreur:
            if connexion:
                connexion.close()
            raise BaseInaccessibleError(
                f"Base SQLite inaccessible ({chemin}) : {erreur}"
            ) from erreur
        self.connexion = connexion

    @contextmanager
    def _transaction(self):
        """Valide en cas de succès, annule et traduit l'erreur sinon."""
        try:
            with self.connexion:
                yield self.connexion
        except sqlite3.Error as erreur:
            raise DaoError(f"Erreur SQLite : {erreur}") from erreur

    def ajouter_produit(self, produit):
        with self._transaction() as db:
            curseur = db.execute(
                "INSERT INTO produits (nom, prix) VALUES (?, ?)",
                (produit.nom, produit.prix),
            )
        produit.id = curseur.lastrowid
        return produit

    def lister_produits(self):
        with self._transaction() as db:
            lignes = db.execute(
                "SELECT id, nom, prix FROM produits ORDER BY id"
            ).fetchall()
        return [Produit(nom, prix, id) for id, nom, prix in lignes]

    def modifier_prix(self, produit_id, prix):
        prix = valider_prix(prix)
        with self._transaction() as db:
            curseur = db.execute(
                "UPDATE produits SET prix = ? WHERE id = ?", (prix, produit_id)
            )
        return curseur.rowcount == 1

    def ajouter_client(self, client):
        try:
            with self.connexion:
                curseur = self.connexion.execute(
                    "INSERT INTO clients (nom, email) VALUES (?, ?)",
                    (client.nom, client.email),
                )
        except sqlite3.IntegrityError as erreur:
            raise EmailDejaUtiliseError(
                f"Email déjà utilisé : {client.email}"
            ) from erreur
        except sqlite3.Error as erreur:
            raise DaoError(f"Erreur SQLite : {erreur}") from erreur
        client.id = curseur.lastrowid
        return client

    def lister_clients(self):
        with self._transaction() as db:
            lignes = db.execute(
                "SELECT id, nom, email FROM clients ORDER BY id"
            ).fetchall()
        return [Client(nom, email, id) for id, nom, email in lignes]

    def rechercher_client_par_email(self, email):
        email = normaliser_email(email)
        with self._transaction() as db:
            ligne = db.execute(
                "SELECT id, nom, email FROM clients WHERE email = ?", (email,)
            ).fetchone()
        return Client(ligne[1], ligne[2], ligne[0]) if ligne else None

    def fermer(self):
        self.connexion.close()
