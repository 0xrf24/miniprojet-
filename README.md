# Mini-projet — Boutique : POO avec SQLite et MySQL

Gestion de produits et de clients avec deux bases de données et une même interface Python.

## Installation

Python **3.9 ou supérieur**. SQLite est inclus dans Python. MySQL demande un serveur et un pilote.

```bash
git clone https://github.com/0xrf24/miniprojet-.git
cd miniprojet-
pip install -r requirements.txt   # seulement pour MySQL
```

## Utilisation

```bash
python main.py                  # demande la base, puis ouvre le menu
python main.py sqlite           # crée boutique.db
python main.py mysql            # crée la base boutique
python main.py sqlite --demo    # insertion, modification, lecture et recherche
```

### Configuration de MySQL

Le serveur doit être démarré. L'utilisateur doit pouvoir créer une base.

| Variable | Valeur par défaut |
|----------|-------------------|
| `MYSQL_HOST` | `127.0.0.1` |
| `MYSQL_PORT` | `3306` |
| `MYSQL_USER` | `root` |
| `MYSQL_PASSWORD` | vide |
| `MYSQL_DATABASE` | `boutique` |

```bash
# Linux / macOS
export MYSQL_USER=root MYSQL_PASSWORD=votre_mot_de_passe
# Windows PowerShell
$env:MYSQL_PASSWORD="votre_mot_de_passe"
```

Aucun mot de passe n'est écrit dans le code.

## Structure

| Fichier | Rôle |
|---------|------|
| `models.py` | Classes `Produit` et `Client`, validation des données |
| `dao.py` | Interface `BoutiqueDao` et exceptions |
| `sqlite_dao.py` | Implémentation SQLite |
| `mysql_dao.py` | Implémentation MySQL |
| `main.py` | Menu en ligne de commande |
| `test_boutique.py` | Tests unitaires |

```text
main.py  ->  BoutiqueDao  <|--  SqliteDao  ->  boutique.db
                          <|--  MysqlDao   ->  serveur MySQL
```

## Étapes réalisées

| Étape | Demande | Réalisation |
|-------|---------|-------------|
| 1 | Classes avec constructeur et `__str__` | `models.py` |
| 2 | Base SQLite et DAO | `sqlite_dao.py` |
| 3 | Base MySQL et mêmes méthodes | `mysql_dao.py` |
| 4 | Menu CLI et tests | `main.py`, `test_boutique.py` |

## Méthodes communes

| Méthode | Requête SQL |
|---------|-------------|
| `ajouter_produit(produit)` | `INSERT INTO produits` |
| `lister_produits()` | `SELECT ... ORDER BY id` |
| `modifier_prix(id, prix)` | `UPDATE produits SET prix` |
| `ajouter_client(client)` | `INSERT INTO clients` |
| `lister_clients()` | `SELECT ... ORDER BY id` |
| `rechercher_client_par_email(email)` | `SELECT ... WHERE email` |

Toutes les valeurs passent par des requêtes paramétrées, ce qui empêche l'injection SQL.

## SQLite et MySQL

| Critère | SQLite | MySQL |
|---------|--------|-------|
| Type | Base embarquée dans un fichier | Serveur, local ou distant |
| Installation | Aucune | Serveur et pilote |
| Paramètre SQL | `?` | `%s` |
| Clé auto-incrémentée | `INTEGER PRIMARY KEY AUTOINCREMENT` | `INT AUTO_INCREMENT PRIMARY KEY` |
| Prix | `REAL` | `DECIMAL(10, 2)` |

## Gestion des erreurs

| Situation | Résultat |
|-----------|----------|
| Base non accessible | `BaseInaccessibleError`, message clair, code de sortie 1 |
| Email déjà utilisé | `EmailDejaUtiliseError` |
| Erreur SQL | `DaoError` |
| Saisie invalide | Message d'erreur, le menu continue |
| Pilote MySQL absent | SQLite reste utilisable |

## Tests

```bash
python -m unittest -v
```

Les tests des deux DAO sont identiques. Ceux de MySQL sont ignorés si aucun serveur n'est
disponible. Ils utilisent la base `boutique_test`, **supprimée après chaque test** :
n'y gardez aucune donnée.

La partie MySQL a été testée avec MariaDB 10.11, compatible avec MySQL.

## Captures d'exécution

Images générées à partir de la sortie réelle des commandes.

### SQLite
![Démonstration SQLite](captures/sqlite.png)

### MySQL (MariaDB)
![Démonstration MySQL](captures/mysql.png)

### Serveur inaccessible
![Erreur de connexion](captures/erreur.png)

### Tests
![Tests unitaires](captures/tests.png)
