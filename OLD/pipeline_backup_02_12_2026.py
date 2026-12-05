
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

# Chemins des fichiers
CSV_FILE = PROJECT_DIR / "base_de_donnees_bookworld.csv"
DB_FILE = PROJECT_DIR / "bookworld_reference.db"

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

    return sales


# ============================================================
# 3. EXTRACTION DES DONNÉES DE RÉFÉRENCE DEPUIS SQLITE
# ============================================================

def extract_reference_data():

    dataframes = {}

    conn = sqlite3.connect(DB_FILE)

    try:
        # Identifier automatiquement les tables présentes dans SQLite
        query_tables = """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table';
        """

        tables_existantes = pd.read_sql_query(
            query_tables,
            conn
        )["name"].tolist()

        # Afficher les tables disponibles et leurs colonnes
        for table in tables_existantes:
            query = f'SELECT * FROM "{table}" LIMIT 0'
            df = pd.read_sql_query(query, conn)
            print(f"\nTable : {table}")
            print("Colonnes :", df.columns.tolist())

        # Tables que l'on souhaite extraire
        tables = tables_existantes 

        # Vérifier que les tables demandées existent
        for table in tables:

            if table not in tables_existantes:
                print(f"Attention : la table {table} n'existe pas.")
                continue

            query = f'''
                SELECT *
                FROM "{table}"
                WHERE is_active = 1
            '''

            dataframes[table] = pd.read_sql_query(
                query,
                conn
            )

            print(f"Table {table} extraite.")

    except sqlite3.Error as erreur:
        raise RuntimeError(
            f"Erreur lors de l'extraction SQLite : {erreur}"
        )

    finally:
        conn.close()

    return dataframes


# ============================================================
# 4. SCRAPING DU CATALOGUE BOOKS TO SCRAPE
# ============================================================

def scrape_books():

    url = "https://books.toscrape.com/"

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )

        response.raise_for_status()

        print("Statut HTTP :", response.status_code)

        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(response.text, "html.parser")

        books_html = soup.find_all(
            "article",
            class_="product_pod"
        )

        books = []

        for book in books_html:

            title_element = book.find("h3").find("a")
            book_name = title_element.get("title")

            price_element = book.find(
                "p",
                class_="price_color"
            )

            price_text = price_element.get_text(strip=True)

            price_gbp = float(
                price_text.replace("£", "").strip()
            )

            books.append({
                "book_name": book_name,
                "price_gbp": price_gbp
            })

        books_df = pd.DataFrame(
            books,
            columns=["book_name", "price_gbp"]
        )

        print(f"{len(books_df)} livres récupérés.")

        return books_df

    except requests.exceptions.RequestException as erreur:

        print("Erreur lors du scraping :", erreur)

        return pd.DataFrame(
            columns=["book_name", "price_gbp"]
        )


# ============================================================
# 5. RÉCUPÉRATION DU TAUX DE CHANGE EUR / GBP
# ============================================================

def get_gbp_rate(date):

    # Vérifier le format de la date
    try:
        datetime.strptime(date, "%Y-%m-%d")

    except ValueError:
        raise ValueError(
            "Format de date invalide. Utiliser YYYY-MM-DD."
        )

    url = f"https://api.frankfurter.dev/v1/{date}"

    params = {
        "base": "EUR",
        "symbols": "GBP"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        # Nombre de GBP pour 1 EUR
        rate = float(data["rates"]["GBP"])

        return rate

    except requests.exceptions.RequestException as erreur:

        print(f"Erreur API pour la date {date} :", erreur)

        return None

    except (KeyError, TypeError, ValueError) as erreur:

        print("Erreur dans les données de l'API :", erreur)

        return None


# ============================================================
# 6. CONVERSION D'UN PRIX GBP EN EUR
# ============================================================

def convert_gbp_to_eur(price_gbp, rate_gbp_per_eur):

    if pd.isna(price_gbp) or pd.isna(rate_gbp_per_eur):
        return None

    if rate_gbp_per_eur == 0:
        return None

    # L'API donne le nombre de GBP pour 1 EUR.
    # Pour convertir GBP en EUR, on divise par le taux.
    price_eur = price_gbp / rate_gbp_per_eur

    return round(price_eur, 2)


# ============================================================
# 7. ENRICHISSEMENT DU DATAFRAME DES VENTES
# ============================================================

def enrich_sales_with_prices(sales, books):

    # Vérifier que la colonne de titre existe
    if SALES_TITLE_COLUMN not in sales.columns:
        raise ValueError(
            f"La colonne {SALES_TITLE_COLUMN} est absente du CSV."
        )

    # Associer le prix GBP au titre du livre
    sales = sales.merge(
        books,
        left_on=SALES_TITLE_COLUMN,
        right_on="book_name",
        how="left",
        suffixes=("", "_catalogue")
    )

    # Récupérer les taux pour chaque date de commande unique
    dates = (
        sales["order_date"]
        .dropna()
        .dt.strftime("%Y-%m-%d")
        .unique()
    )

    rates = {}

    for date in dates:
        rates[date] = get_gbp_rate(date)

    # Associer à chaque vente le taux correspondant à sa date
    sales["exchange_rate"] = (
        sales["order_date"]
        .dt.strftime("%Y-%m-%d")
        .map(rates)
    )

    # Convertir le prix GBP en EUR
    sales["price_eur"] = sales.apply(
        lambda row: convert_gbp_to_eur(
            row["price_gbp"],
            row["exchange_rate"]
        ),
        axis=1
    )

    return sales


# ============================================================
# 8. FONCTION PRINCIPALE DU PIPELINE
# ============================================================

def run_pipeline():

    print("\n===== DÉMARRAGE DU PIPELINE =====")

    # Extraction du CSV
    sales = extract_sales()

    # Extraction des tables SQLite
    reference_data = extract_reference_data()

    # Scraping du catalogue
    books = scrape_books()

    # Enrichissement des ventes avec les prix et les euros
    sales = enrich_sales_with_prices(sales, books)

    # Rassembler tous les DataFrames dans un dictionnaire
    dataframes = {
        "sales": sales,
        "channels": reference_data["channels"],
        "countries": reference_data["countries"],
        "category_rules": reference_data["category_rules"],
        "books": books
    }

    print("\n===== PIPELINE TERMINÉ =====")

    return dataframes


# ============================================================
# 9. POINT D'ENTRÉE DU SCRIPT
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
