"""Étape 4 : menu en ligne de commande.

Usage : python main.py [sqlite|mysql] [--demo]
"""
import sys

from dao import DaoError
from models import Client, Produit

MENU = """
1. Ajouter un produit
2. Lister les produits
3. Modifier le prix d'un produit
4. Ajouter un client
5. Lister les clients
6. Rechercher un client par email
0. Quitter"""


def creer_dao(base):
    """Retourne le DAO demandé. Le pilote MySQL n'est importé qu'au besoin."""
    if base == "sqlite":
        from sqlite_dao import SqliteDao

        return SqliteDao()
    if base == "mysql":
        try:
            from mysql_dao import MysqlDao
        except ImportError as erreur:
            raise DaoError(
                "Pilote MySQL absent : pip install -r requirements.txt"
            ) from erreur
        return MysqlDao()
    raise DaoError(f"Base inconnue : {base} (sqlite ou mysql).")


def lire_prix(texte):
    try:
        return float(texte.strip().replace(",", "."))
    except ValueError:
        raise ValueError("Le prix doit être un nombre.") from None


def afficher(elements):
    for element in elements:
        print(element)
    if not elements:
        print("Aucun résultat.")


def executer(dao, choix):
    if choix == "1":
        nom = input("Nom : ")
        produit = Produit(nom, lire_prix(input("Prix : ")))
        print("Ajouté :", dao.ajouter_produit(produit))
    elif choix == "2":
        afficher(dao.lister_produits())
    elif choix == "3":
        try:
            identifiant = int(input("Id du produit : "))
        except ValueError:
            raise ValueError("L'id doit être un entier.") from None
        if dao.modifier_prix(identifiant, lire_prix(input("Nouveau prix : "))):
            print("Prix modifié.")
        else:
            print("Produit introuvable.")
    elif choix == "4":
        client = Client(input("Nom : "), input("Email : "))
        print("Ajouté :", dao.ajouter_client(client))
    elif choix == "5":
        afficher(dao.lister_clients())
    elif choix == "6":
        client = dao.rechercher_client_par_email(input("Email : "))
        print(client or "Client introuvable.")
    else:
        print("Choix inconnu.")


def menu(dao):
    while True:
        print(MENU)
        try:
            choix = input("Choix : ").strip()
            if choix == "0":
                return
            executer(dao, choix)
        except (ValueError, DaoError) as erreur:
            print("Erreur :", erreur)
        except (EOFError, KeyboardInterrupt):
            print()
            return


def demo(dao):
    """Teste l'insertion, la lecture, la recherche et la modification."""
    produit = dao.ajouter_produit(Produit("Clavier", 150))
    print("Ajouté :", produit)
    try:
        print("Ajouté :", dao.ajouter_client(Client("Sara", "sara@example.com")))
    except DaoError as erreur:
        print("Erreur :", erreur)
    dao.modifier_prix(produit.id, 135.5)
    print("Produits :")
    afficher(dao.lister_produits())
    print("Clients :")
    afficher(dao.lister_clients())
    print("Recherche :", dao.rechercher_client_par_email("sara@example.com"))


def main(arguments):
    options = [a for a in arguments if a != "--demo"]
    try:
        if options:
            base = options[0].lower()
        else:
            base = input("Base (sqlite/mysql) [sqlite] : ").strip().lower() or "sqlite"
        with creer_dao(base) as dao:
            if "--demo" in arguments:
                demo(dao)
            else:
                menu(dao)
    except DaoError as erreur:
        print("Erreur :", erreur)
        return 1
    except (EOFError, KeyboardInterrupt):
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
