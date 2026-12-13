"""Tests : modèles, DAO SQLite, DAO MySQL (si disponible) et menu.

Les tests MySQL utilisent la base boutique_test, supprimée après chaque test.
"""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import main
from dao import BaseInaccessibleError, DaoError, EmailDejaUtiliseError
from models import Client, Produit
from sqlite_dao import SqliteDao

try:
    from mysql_dao import MysqlDao

    with MysqlDao(database="boutique_test"):
        MYSQL_DISPONIBLE = True
except (ImportError, BaseInaccessibleError):
    MYSQL_DISPONIBLE = False


class TestModeles(unittest.TestCase):
    def test_affichage(self):
        self.assertEqual(
            str(Produit("Stylo", 2.5, 1)), "Produit #1 : Stylo - 2.50 €"
        )
        self.assertEqual(
            str(Client("Ali", "Ali@Example.com", 2)),
            "Client #2 : Ali <ali@example.com>",
        )

    def test_valeurs_invalides(self):
        for prix in (-1, float("nan"), float("inf"), "5", None, True):
            with self.subTest(prix=prix):
                with self.assertRaises(ValueError):
                    Produit("A", prix)
        for nom in ("", "  ", None, "x" * 101):
            with self.subTest(nom=nom):
                with self.assertRaises(ValueError):
                    Produit(nom, 1)
        for email in ("", "abc", "a@b", None):
            with self.subTest(email=email):
                with self.assertRaises(ValueError):
                    Client("A", email)


class ContratDao:
    """Tests communs : les deux bases doivent se comporter de la même façon."""

    def creer(self):
        raise NotImplementedError

    def setUp(self):
        self.dao = self.creer()
        self.addCleanup(self.dao.fermer)

    def test_base_vide(self):
        self.assertEqual(self.dao.lister_produits(), [])
        self.assertEqual(self.dao.lister_clients(), [])

    def test_produits(self):
        produit = self.dao.ajouter_produit(Produit("Clavier", 150))
        self.assertIsNotNone(produit.id)
        self.assertTrue(self.dao.modifier_prix(produit.id, 99.9))
        self.assertTrue(self.dao.modifier_prix(produit.id, 99.9))  # inchangé
        lu = self.dao.lister_produits()[0]
        self.assertEqual((lu.id, lu.nom, lu.prix), (produit.id, "Clavier", 99.9))

    def test_produit_introuvable(self):
        self.assertFalse(self.dao.modifier_prix(999, 1))

    def test_clients(self):
        self.dao.ajouter_client(Client("Sara", "sara@example.com"))
        client = self.dao.rechercher_client_par_email("SARA@example.com")
        self.assertEqual(client.nom, "Sara")
        self.assertEqual(len(self.dao.lister_clients()), 1)
        self.assertIsNone(self.dao.rechercher_client_par_email("x@example.com"))

    def test_email_unique(self):
        self.dao.ajouter_client(Client("A", "a@example.com"))
        with self.assertRaises(EmailDejaUtiliseError):
            self.dao.ajouter_client(Client("B", "a@example.com"))
        self.assertEqual(len(self.dao.lister_clients()), 1)

    def test_injection_sql_sans_effet(self):
        nom = "'); DROP TABLE produits; --"
        self.dao.ajouter_produit(Produit(nom, 1))
        self.assertEqual(self.dao.lister_produits()[0].nom, nom)


class TestSqliteDao(ContratDao, unittest.TestCase):
    def creer(self):
        return SqliteDao(":memory:")

    def test_base_inaccessible(self):
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(BaseInaccessibleError):
                SqliteDao(dossier)

    def test_donnees_persistantes(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "boutique.db"
            with SqliteDao(chemin) as dao:
                dao.ajouter_produit(Produit("Stylo", 2))
            with SqliteDao(chemin) as dao:
                self.assertEqual(dao.lister_produits()[0].nom, "Stylo")


@unittest.skipUnless(MYSQL_DISPONIBLE, "serveur MySQL non disponible")
class TestMysqlDao(ContratDao, unittest.TestCase):
    def creer(self):
        dao = MysqlDao(database="boutique_test")
        self.addCleanup(self.supprimer_base)
        return dao

    def supprimer_base(self):
        with MysqlDao(database="boutique_test") as dao:
            with dao._curseur() as curseur:
                curseur.execute("DROP DATABASE boutique_test")

    def test_serveur_inaccessible(self):
        with self.assertRaises(BaseInaccessibleError):
            MysqlDao(port=1)


class TestMenu(unittest.TestCase):
    def lancer(self, *saisies):
        dao = SqliteDao(":memory:")
        with mock.patch("builtins.input", side_effect=saisies):
            with redirect_stdout(io.StringIO()) as sortie:
                with mock.patch("main.creer_dao", return_value=dao):
                    self.assertEqual(main.main(["sqlite"]), 0)
        return sortie.getvalue()

    def test_parcours_complet(self):
        sortie = self.lancer(
            "1", "Stylo", "2,5", "2", "3", "1", "3", "4", "Ali", "ali@example.com",
            "5", "6", "ali@example.com", "0",
        )
        for attendu in ("Stylo - 2.50", "Prix modifié", "Client #1 : Ali"):
            self.assertIn(attendu, sortie)

    def test_saisies_invalides(self):
        sortie = self.lancer("1", "Stylo", "abc", "3", "x", "9", "0")
        self.assertIn("Le prix doit être un nombre", sortie)
        self.assertIn("L'id doit être un entier", sortie)
        self.assertIn("Choix inconnu", sortie)

    def test_base_inconnue(self):
        with redirect_stdout(io.StringIO()) as sortie:
            self.assertEqual(main.main(["oracle"]), 1)
        self.assertIn("Base inconnue", sortie.getvalue())

    def test_demo_et_choix_de_la_base(self):
        dao = SqliteDao(":memory:")
        with mock.patch("builtins.input", return_value=""):
            with redirect_stdout(io.StringIO()) as sortie:
                with mock.patch("main.creer_dao", return_value=dao) as creer:
                    self.assertEqual(main.main(["--demo"]), 0)
        creer.assert_called_once_with("sqlite")
        self.assertIn("Recherche : Client #1 : Sara", sortie.getvalue())

    def test_listes_vides_et_introuvables(self):
        sortie = self.lancer("2", "3", "9", "1", "6", "x@example.com", "0")
        for attendu in (
            "Aucun résultat",
            "Produit introuvable",
            "Client introuvable",
        ):
            self.assertIn(attendu, sortie)

    def test_fin_de_saisie(self):
        self.lancer(EOFError)

    def test_erreur_sql_traduite(self):
        dao = SqliteDao(":memory:")
        dao.fermer()
        with self.assertRaises(DaoError):
            dao.lister_produits()
        with self.assertRaises(DaoError):
            dao.ajouter_client(Client("A", "a@example.com"))


if __name__ == "__main__":
    unittest.main()
