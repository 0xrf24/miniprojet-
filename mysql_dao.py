"""Étape 3 : accès aux données avec MySQL.

Configuration par variables d'environnement : MYSQL_HOST, MYSQL_PORT,
MYSQL_USER, MYSQL_PASSWORD et MYSQL_DATABASE.
"""
import os
import re
from contextlib import contextmanager

import mysql.connector
from mysql.connector import errorcode
from mysql.connector.constants import ClientFlag

from dao import BaseInaccessibleError, BoutiqueDao, DaoError, EmailDejaUtiliseError
from models import Client, Produit, normaliser_email, valider_prix

TABLES = (
    """
    CREATE TABLE IF NOT EXISTS produits (
        id   INT AUTO_INCREMENT PRIMARY KEY,
        nom  VARCHAR(100) NOT NULL,
        prix DECIMAL(10, 2) NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS clients (
        id    INT AUTO_INCREMENT PRIMARY KEY,
        nom   VARCHAR(100) NOT NULL,
        email VARCHAR(255) NOT NULL UNIQUE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
)


class MysqlDao(BoutiqueDao):
    def __init__(
        self, host=None, port=None, user=None, password=None, database=None
    ):
        host = host or os.getenv("MYSQL_HOST", "127.0.0.1")
        port = port or os.getenv("MYSQL_PORT", "3306")
        user = user or os.getenv("MYSQL_USER", "root")
        if password is None:
            password = os.getenv("MYSQL_PASSWORD", "")
        database = database or os.getenv("MYSQL_DATABASE", "boutique")
        # Un nom de base ne peut pas être un paramètre SQL : on le vérifie.
        if not re.fullmatch(r"\w+", database):
            raise BaseInaccessibleError(f"Nom de base invalide : {database!r}")

        connexion = None
        try:
            connexion = mysql.connector.connect(
                host=host,
                port=int(port),
                user=user,
                password=password,
                autocommit=True,
                connection_timeout=5,
                # rowcount compte les lignes trouvées, même si le prix est inchangé
                client_flags=[ClientFlag.FOUND_ROWS],
            )
            curseur = connexion.cursor()
            curseur.execute(f"CREATE DATABASE IF NOT EXISTS `{database}`")
            curseur.execute(f"USE `{database}`")
            for table in TABLES:
                curseur.execute(table)
            curseur.close()
        except (mysql.connector.Error, ValueError) as erreur:
            if connexion:
                connexion.close()
            raise BaseInaccessibleError(
                f"Base MySQL inaccessible ({host}:{port}) : {erreur}"
            ) from erreur
        self.connexion = connexion

    @contextmanager
    def _curseur(self):
        """Fournit un curseur, le ferme et traduit les erreurs."""
        curseur = None
        try:
            curseur = self.connexion.cursor()
            yield curseur
        except mysql.connector.Error as erreur:
            if erreur.errno == errorcode.ER_DUP_ENTRY:
                raise EmailDejaUtiliseError("Email déjà utilisé.") from erreur
            raise DaoError(f"Erreur MySQL : {erreur}") from erreur
        finally:
            if curseur:
                curseur.close()

    def ajouter_produit(self, produit):
        with self._curseur() as curseur:
            curseur.execute(
                "INSERT INTO produits (nom, prix) VALUES (%s, %s)",
                (produit.nom, produit.prix),
            )
            produit.id = curseur.lastrowid
        return produit

    def lister_produits(self):
        with self._curseur() as curseur:
            curseur.execute("SELECT id, nom, prix FROM produits ORDER BY id")
            lignes = curseur.fetchall()
        # MySQL retourne les DECIMAL sous forme de Decimal.
        return [Produit(nom, float(prix), id) for id, nom, prix in lignes]

    def modifier_prix(self, produit_id, prix):
        prix = valider_prix(prix)
        with self._curseur() as curseur:
            curseur.execute(
                "UPDATE produits SET prix = %s WHERE id = %s", (prix, produit_id)
            )
            return curseur.rowcount == 1

    def ajouter_client(self, client):
        with self._curseur() as curseur:
            curseur.execute(
                "INSERT INTO clients (nom, email) VALUES (%s, %s)",
                (client.nom, client.email),
            )
            client.id = curseur.lastrowid
        return client

    def lister_clients(self):
        with self._curseur() as curseur:
            curseur.execute("SELECT id, nom, email FROM clients ORDER BY id")
            lignes = curseur.fetchall()
        return [Client(nom, email, id) for id, nom, email in lignes]

    def rechercher_client_par_email(self, email):
        email = normaliser_email(email)
        with self._curseur() as curseur:
            curseur.execute(
                "SELECT id, nom, email FROM clients WHERE email = %s", (email,)
            )
            ligne = curseur.fetchone()
        return Client(ligne[1], ligne[2], ligne[0]) if ligne else None

    def fermer(self):
        self.connexion.close()
