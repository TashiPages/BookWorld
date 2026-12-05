
import pandas as pd
import sqlite3
import requests

from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path


# ============================================================
# 1. PARAMÈTRES DU PROJET
# ============================================================

# Le dossier dans lequel se trouve pipeline.py
PROJECT_DIR = Path(__file__).resolve().parent

# Chemins des fichiers origin données
CSV_FILE = PROJECT_DIR / "base_de_donnees_bookworld.csv"
DB_FILE = PROJECT_DIR / "bookworld_reference.db"

# Chemins des fichiers que vont etre crées dans le projet

SCHEMA_FILE = PROJECT_DIR / "schema_final.sql"
DB_FINAL = PROJECT_DIR / "bookworld_final.db"

# Nom de la colonne contenant le titre du livre dans le CSV
SALES_TITLE_COLUMN = "book_name"


# ============================================================
# 2. EXTRACTION DES VENTES DEPUIS LE CSV
# ============================================================

def extract_sales():

    sales = pd.read_csv(CSV_FILE)

    # Transformer la colonne de date au format datetime
    sales["order_date"] = pd.to_datetime(
        sales["order_date"],
        errors="coerce"
    )

    print("Extraction des ventes terminée.")
    print(sales.info())
    print(f"Valeurs uniques dans country_code: {sales['country_code'].unique()}")

    return sales


# ============================================================
# 3. EXTRACTION DES DONNÉES DE RÉFÉRENCE DEPUIS SQLITE
# ============================================================


def extract_reference_data():

    dataframes = {}

    conn = sqlite3.connect(DB_FILE)

    try:
        cursor = conn.cursor()
        print("Connexion à la base de données réussie.")

        # Lister les tables existantes pour connaître leurs noms réels
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables_existantes = cursor.fetchall()
        print("Tables disponibles dans la base de données :", tables_existantes)


        # Extraction des pays correspondant aux ventes
        countries = pd.read_sql_query(
            """
            SELECT *
            FROM countries
            WHERE country_code IN ('ES', 'FR', 'IT', 'DE', 'BE', 'NL', 'PT', 'IE')""",
            conn
        )

        print("TABLE : countries filtrée")
        print(countries.head())
        countries.info()
        print(f"Primary Keys - valeurs uniques : {countries['country_code'].unique()}")

        # Extraction de la table channels
        channels = pd.read_sql_query(
            "SELECT * FROM channels",
            conn
        )

        print("TABLE : channels")
        print(channels.head())
        channels.info()
        print(f"Primary Keys - valeurs uniques : {channels['channel_code'].unique()}")

        # Extraction de la table category_rules
        category_rules = pd.read_sql_query(
            "SELECT * FROM category_rules",
            conn
        )

        print("TABLE : category_rules")
        print(category_rules.head())
        category_rules.info()
        print(f"Primary Keys - valeurs uniques : {category_rules['category_name'].unique()}")

        # Stockage des DataFrames dans le dictionnaire
        dataframes["countries"] = countries
        dataframes["channels"] = channels
        dataframes["category_rules"] = category_rules

    except sqlite3.Error as erreur:
        print("Erreur SQLite :", erreur)

    finally:
        conn.close()

    return dataframes


# ============================================================
# 4. SCRAPING DU CATALOGUE BOOKS TO SCRAPE
# ============================================================

# scraping du catalogue de livres à partir de la première page du site books.toscrape.com

from bs4 import BeautifulSoup


def scrape_books():

    # ETAPE 1 : Définir l'adresse de la première page du site
    url = "https://books.toscrape.com/"

    try:
        # ETAPE 2 : Envoyer une requête HTTP pour récupérer la page
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )

        # Vérifier que la requête a fonctionné
        response.raise_for_status()

        # Afficher le statut de la requête HTTP
        print("Statut de la requête HTTP :", response.status_code)

        #  Lire le contenu HTML de la page et éviter certains problèmes d'affichage des caractères spéciaux, comme les accents
        response.encoding = response.apparent_encoding

        print("Contenu HTML de la page :", response.apparent_encoding)

        # Transformer le HTML en objet BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")

        # Identifier tous les blocs correspondant aux livres
        books_html = soup.find_all("article", class_="product_pod")

        # Liste qui va contenir les livres extraits
        books = []

        # Parcourir chaque livre de la première page
        for book in books_html:

            # Récupérer le nom complet du livre
            title_element = book.find("h3").find("a")
            book_name = title_element.get("title")

            # Récupérer le prix affiché sur le site
            price_element = book.find("p", class_="price_color")
            price_text = price_element.get_text(strip=True)


            # Supprimer le symbole £ et convertir le prix en nombre décimal
            price_gbp = float(price_text.replace("£", "").strip())

            # Récupérer le lien de la fiche du livre
            book_link = title_element.get("href")

            # Construire l'URL complète sans urljoin
            book_url = url + book_link

            # ETAPE 5 : Accéder à la fiche du livre
            book_response = requests.get(
                book_url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=15
            )

            book_response.raise_for_status()

            book_soup = BeautifulSoup(
                book_response.text,
                "html.parser"
            )

            # Récupérer la catégorie
            breadcrumb = book_soup.find(
                "ul",
                class_="breadcrumb"
            )

            category = None

            if breadcrumb:
                links = breadcrumb.find_all("a")

                if len(links) >= 3:
                    category = links[2].get_text(strip=True)




            # Ajouter les informations dans la liste
            books.append({
                "book_name": book_name,
                "price_gbp": price_gbp,
                "category_name": category
            })

        # ETAPE 6 : Transformer la liste en DataFrame Pandas
        books_df = pd.DataFrame(
            books,
            columns=["book_name", "price_gbp", "category_name"]
        )

        # Retourner les données pour la suite du pipeline
        return books_df

    # ETAPE 7 : Gérer les erreurs de connexion et de requête -> si le site est inaccessible -> Affiche un message d'erreur et crée un DataFrame vide
    except requests.exceptions.RequestException as erreur:
        print("Erreur lors de la récupération du site :", erreur)
        return pd.DataFrame(columns=["book_name", "price_gbp","category_names"])


# ============================================================
# 5. RÉCUPÉRATION DU TAUX DE CHANGE EUR / GBP et  6. CONVERSION D'UN PRIX GBP EN EUR
# ============================================================

#definit parametres API

def definir_parametres_api(sales):

    # Récupérer les dates min et max
    date_min = sales["order_date"].min().strftime("%Y-%m-%d")
    date_max = sales["order_date"].max().strftime("%Y-%m-%d")

    # Construire l'URL de l'API
    url = f"https://api.frankfurter.dev/v1/{date_min}..{date_max}"

    # Définir les paramètres de conversion
    params = {
        "base": "EUR",
        "symbols": "GBP"
    }

    return url, params

#Récupérer les données JSON de l'API

def recuperer_donnees_api(url, params):

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        # Vérifier le statut HTTP
        response.raise_for_status()

        # Transformer la réponse en dictionnaire Python
        data = response.json()

        return data

    except requests.exceptions.RequestException as erreur:
        print("Erreur lors de l'appel à l'API :", erreur)
        return None

    except ValueError as erreur:
        print("Erreur lors de la lecture du JSON :", erreur)
        return None

#Vérifier la structure JSON et transformer en DataFrame
def transformer_json_en_dataframe(data):

    # Vérifier que les données sont bien un dictionnaire
    if not isinstance(data, dict):
        raise ValueError("Les données reçues ne sont pas un dictionnaire.")

    # Vérifier la présence des clés nécessaires
    cles_requises = [
        "amount",
        "base",
        "start_date",
        "end_date",
        "rates"
    ]

    for cle in cles_requises:
        if cle not in data:
            raise ValueError(f"Clé manquante dans le JSON : {cle}")

    # Vérifier les informations principales
    if data["base"] != "EUR":
        raise ValueError("La devise de référence doit être EUR.")

    if not isinstance(data["rates"], dict):
        raise ValueError("La structure des taux est invalide.")

    # Transformer les taux en DataFrame
    rates_df = pd.DataFrame.from_dict(
        data["rates"],
        orient="index"
    )

    # Transformer l'index en colonne
    rates_df = rates_df.reset_index()

    # Renommer les colonnes
    rates_df.columns = ["order_date", "exchange_rate"]

    return rates_df

#Convertir les colonnes aux bons formats

def convertir_types_dataframe(rates_df):

    rates_df = rates_df.copy()

    # Convertir la date au format datetime
    rates_df["order_date"] = pd.to_datetime(
        rates_df["order_date"],
        errors="raise"
    )

    # Convertir le taux de change au format float
    rates_df["exchange_rate"] = pd.to_numeric(
        rates_df["exchange_rate"],
        errors="raise"
    ).astype(float)

    return rates_df


#Exécuter tout le processus dans une fonction main_api

def main_api(sales):

    # 1. Définir les paramètres
    url, params = definir_parametres_api(sales)

    # 2. Récupérer les données JSON
    data = recuperer_donnees_api(url, params)

    # Vérifier que l'appel API a fonctionné
    if data is None:
        return None

    # 3. Transformer le JSON en DataFrame
    rates_df = transformer_json_en_dataframe(data)

    # 4. Convertir les types
    rates_df = convertir_types_dataframe(rates_df)

    return rates_df

def run_pipeline():

    # 1. Extraction des ventes depuis le CSV
    sales = extract_sales()

    # 2. Extraction des données de référence SQLite
    dataframes = extract_reference_data()

    # 3. Scraping du catalogue de livres
    books_df = scrape_books()

    # 4. Récupération des taux de change
    rates_df = main_api(sales)

    if rates_df is None:
        raise RuntimeError("Impossible de récupérer les taux de change.")

    # 5. Création du dictionnaire global
    dictionnaire_global = {
        'sales': sales,
        'channels': dataframes['channels'],
        'countries': dataframes['countries'],
        'category_rules': dataframes['category_rules'],
        'books': books_df,
        'rates': rates_df
    }

    # 6. Récupération des DataFrames
    sales_df = dictionnaire_global['sales']
    channels_db = dictionnaire_global['channels']
    countries_df = dictionnaire_global['countries']
    category_rules_df = dictionnaire_global['category_rules']

# ============================================================
    # 7. Création de la table globale
# ============================================================
    df_global = (
        sales_df
        .merge(books_df, on='book_name', how='left')
        .merge(channels_db, on='channel_code', how='left')
        .merge(countries_df, on='country_code', how='left')
        .merge(category_rules_df, on='category_name', how='left')
        .merge(rates_df, on='order_date', how='left')
    )

    # Supprimer les colonnes is_active
    df_global = df_global.drop(
        columns=df_global.filter(regex="^is_active").columns
    )

# ============================================================
    # 8. Calcul des revenues et price en euro 
# ============================================================
    df_global['price_eur'] = (
        df_global['price_gbp'] / df_global['exchange_rate']
    ).astype(float).round(2)

    df_global['revenue_gbp'] = (
        df_global['price_gbp'] * df_global['quantity']
    ).astype(float).round(2)

    df_global['revenue_eur'] = (
        df_global['price_eur'] * df_global['quantity']
    ).astype(float).round(2)

# ============================================================
    # 9. Création de sales_by_country
# ============================================================
    sales_by_country = (
        df_global.groupby(["country_code", "country_name"])
        .agg({
            "order_id": "count",
            "quantity": "sum",
            "revenue_gbp": "sum",
            "revenue_eur": "sum"
        })
        .round(2)
        .reset_index()
    )

    sales_by_country = sales_by_country.rename(columns={
        'order_id': 'total_orders',
        'quantity': 'total_quantity',
        'revenue_gbp': 'total_revenue_gbp',
        'revenue_eur': 'total_revenue_eur'
    })

    sales_by_country = sales_by_country.sort_values(
        by='country_code'
    ).reset_index(drop=True)

    dictionnaire_global['sales_by_country'] = sales_by_country
# ============================================================	
    # 10. Préparation de la base finale (RGPD)
# ============================================================
    df_final = df_global.copy()

    colonnes_personnelles = [
        "customer_first_name",
        "customer_last_name"
    ]

    df_final = df_final.drop(
        columns=[
            col for col in colonnes_personnelles
            if col in df_final.columns
        ]
    )

    # Vérification RGPD
    for col in colonnes_personnelles:
        assert col not in df_final.columns

    print("Vérification RGPD réussie.")

    # Ajouter les résultats au dictionnaire
    dictionnaire_global['df_global'] = df_global
    dictionnaire_global['df_final'] = df_final

    # Création et alimentation de la base finale
    creer_base_finale(df_final, sales_by_country)

    return dictionnaire_global


# ============================================================
# 11. CREATION ET ALIMENTATION DE LA BASE FINALE
# ============================================================


def creer_base_finale(df_final, sales_by_country):

    # Vérifier que le fichier SQL existe
    if not SCHEMA_FILE.exists():
        raise FileNotFoundError(
            f"Fichier SQL introuvable : {SCHEMA_FILE}"
        )

    # Lire les instructions SQL
    with open(SCHEMA_FILE, "r", encoding="utf-8") as fichier:
        schema_sql = fichier.read()

    # Préparer les colonnes de la table sales
    colonnes_sales = [
        "order_id",
        "order_date",
        "country_code",
        "channel_code",
        "book_name",
        "category_name",
        "quantity",
        "price_eur",
        "revenue_eur"
    ]

    sales_sql = df_final[colonnes_sales].copy()

    # Convertir les dates en texte compatible avec SQLite
    sales_sql["order_date"] = (
        pd.to_datetime(sales_sql["order_date"], errors="coerce")
        .dt.strftime("%Y-%m-%d")
    )

    # Préparer les colonnes de l'agrégation
    aggregation_sql = sales_by_country.copy()


    colonnes_aggregation = [
        "country_code",
        "country_name",
        "total_orders",
        "total_quantity",
        "total_revenue_gbp",
        "total_revenue_eur"
    ]

    aggregation_sql = aggregation_sql[colonnes_aggregation]

    # Créer la connexion à la base finale
    conn = sqlite3.connect(DB_FINAL)

    try:
        # Créer les tables à partir du fichier schema_final.sql
        conn.executescript(schema_sql)

        # Vider les anciennes données pour éviter les doublons
        conn.execute("DELETE FROM sales")
        conn.execute("DELETE FROM sales_by_country")

        # Insérer les ventes détaillées
        sales_sql.to_sql(
            "sales",
            conn,
            if_exists="append",
            index=False
        )

        # Insérer les ventes agrégées par pays
        aggregation_sql.to_sql(
            "sales_by_country",
            conn,
            if_exists="append",
            index=False
        )

        conn.commit()

        print("Base finale créée et alimentée avec succès !")
        print("Emplacement :", DB_FINAL)

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ============================================================
# 12. POINT D'ENTRÉE DU SCRIPT
# ============================================================

def main():

    dataframes = run_pipeline()

    # Afficher un résumé des données extraites
    for name, df in dataframes.items():

        print(f"\n--- {name} ---")
        print("Nombre de lignes :", len(df))
        print(df.head())


if __name__ == "__main__":
    main()
