# BookWorld
Projet Final DataBird
# BookWorld – Pipeline de données et API

## 1. Présentation du projet

BookWorld est un projet de traitement et de mise à disposition de données pour une entreprise fictive de vente de livres en ligne.

L'objectif est de construire un pipeline de données permettant de collecter, nettoyer, transformer et agréger des informations provenant de plusieurs sources.

Le projet comprend également une API REST développée avec Flask afin de consulter les ventes agrégées par pays.

## 2. Technologies utilisées

- **Python** : développement du pipeline et de l'API.
- **Pandas** : manipulation et transformation des données.
- **SQLite** : stockage des données.
- **BeautifulSoup** : scraping du catalogue de livres.
- **Requests** : récupération des données depuis des API et des sites web.
- **Flask** : création de l'API REST.
- **Git et GitHub** : versionnement et publication du projet.

## 3. Structure du projet

| Fichier | Description |
|---|---|
| `pipeline.py` | Collecte, nettoyage, transformation et agrégation des données. |
| `api.py` | API REST permettant de consulter les ventes par pays. |
| `schema_final.sql` | Définition de la structure de la base de données finale. |
| `base_de_donnees_bookworld.csv` | Fichier CSV contenant les données de ventes sources. |
| `bookworld_reference.db` | Base SQLite contenant les données de référence. |
| `bookworld_final.db` | Base SQLite finale alimentée par le pipeline. |
| `requirements.txt` | Liste des dépendances Python. |
| `README.md` | Documentation du projet. |
| `.gitignore` | Liste des fichiers à ne pas versionner. |

## 4. Installation du projet

### Prérequis

- Python 3 installé.
- Git installé.
- Un accès à Internet pour récupérer les données externes.

### Récupération du projet

Cloner le dépôt GitHub :

```bash
git clone git@github.com:VOTRE_NOM_UTILISATEUR/BookWorld.git
cd BookWorld
```

Remplacer `VOTRE_NOM_UTILISATEUR` par son nom d'utilisateur GitHub.

### Création d'un environnement virtuel

Sous Windows :

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Sous macOS ou Linux :

```bash
python3 -m venv venv
source venv/bin/activate
```

### Installation des dépendances

```bash
pip install -r requirements.txt
```

## 5. Exécution du pipeline de données

Vérifier que les fichiers sources nécessaires sont présents dans le dossier du projet.

Lancer ensuite :

```bash
python pipeline.py
```

Le pipeline réalise les principales opérations suivantes :

1. Chargement des données de ventes depuis le fichier CSV.
2. Lecture des données de référence depuis la base SQLite.
3. Collecte des informations du catalogue de livres par scraping.
4. Récupération du taux de change GBP/EUR depuis l'API Frankfurter.
5. Nettoyage et transformation des données.
6. Conversion des montants en euros.
7. Agrégation des ventes par pays.
8. Suppression des données personnelles non nécessaires, notamment les noms et prénoms des clients.
9. Création et alimentation de la base de données finale `bookworld_final.db`.

## 6. Lancement de l'API REST

Après l'exécution du pipeline, démarrer l'API avec :

```bash
python api.py
```

L'API est alors accessible à l'adresse :

`http://127.0.0.1:5000`

### Vérification du fonctionnement de l'API

Ouvrir cette adresse dans un navigateur :

`http://127.0.0.1:5000/health`

La réponse attendue est :

```json
{
  "status": "ok"
}
```

### Consultation des ventes par pays

L'endpoint permettant de consulter les ventes agrégées est :

`GET http://127.0.0.1:5000/sales-by-country`

Cet endpoint renvoie les informations suivantes :

- Code et nom du pays.
- Nombre de commandes.
- Quantité totale de livres vendus.
- Chiffre d'affaires en GBP.
- Chiffre d'affaires en EUR.

## 7. Authentification par token

L'accès à l'endpoint `/sales-by-country` est protégé par un token.

Pour le projet en environnement de développement, le token configuré dans `api.py` est :

```text
bookworld-dev-token
```

Le token doit être transmis dans l'en-tête HTTP `Authorization`, avec le préfixe `Bearer`.

Exemple avec PowerShell :

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:5000/sales-by-country" `
  -Method GET `
  -Headers @{Authorization = "Bearer bookworld-dev-token"}
```

Une requête sans token valide renvoie une erreur HTTP `401`.

**Remarque de sécurité :** ce token est un token de développement destiné aux tests. Pour une utilisation en production, il doit être stocké dans une variable d'environnement et ne pas être publié dans le dépôt GitHub.

## 8. Authentification GitHub par clé SSH

La clé SSH permet de s'authentifier auprès de GitHub pour cloner le dépôt et envoyer les modifications sans saisir ses identifiants à chaque opération.

Pour générer une clé SSH :

```bash
ssh-keygen -t ed25519 -C "votre_email"
```

Afficher la clé publique sous Windows :

```powershell
Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub
```

Copier le contenu de la clé publique, puis l'ajouter dans GitHub :

**Settings → SSH and GPG keys → New SSH key**

Tester la connexion :

```bash
ssh -T git@github.com
```

La clé SSH est différente du token utilisé par l'API BookWorld : la clé SSH sert à accéder au dépôt GitHub, tandis que le token de l'API sert à protéger les données des ventes.

## 9. Protection des données personnelles

Le pipeline applique le principe de minimisation des données du RGPD.

Les noms et prénoms des clients sont supprimés avant l'enregistrement des données dans la base finale, car ils ne sont pas nécessaires à l'analyse des ventes par pays.

## 10. Auteur

Tania Lucas - Projet réalisé dans le cadre du projet final de la formation Data Analyste de DataBird
