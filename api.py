
from flask import Flask, jsonify, request
import pandas as pd
import sqlite3

# ============================================================
# 1. CONFIGURATION
# ============================================================

DB_PATH = "bookworld_final.db"

app = Flask(__name__)

API_TOKEN = "bookworld-dev-token"


# ============================================================
# 2. FONCTION POUR EXECUTER LES REQUETES SQL
# ============================================================

def run_query(query):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


# ============================================================
# 3. AUTHENTIFICATION PAR TOKEN
# ============================================================

def check_token():
    token = request.headers.get("Authorization")

    if token != f"Bearer {API_TOKEN}":
        return False

    return True


# ============================================================
# 4. ENDPOINT DE SANTE
# ============================================================

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


# ============================================================
# 5. ENDPOINT DES VENTES PAR PAYS
# ============================================================

@app.route("/sales-by-country", methods=["GET"])
def sales_by_country():

    # Vérification du token
    if not check_token():
        return jsonify({"error": "Token invalide ou manquant"}), 401

    query = """
    SELECT *
    FROM sales_by_country
    ORDER BY country_name
    """

    df = run_query(query)

    return jsonify({
        "count": len(df),
        "sales_by_country": df.to_dict(orient="records")
    })


# ============================================================
# 6. POINT D'ENTREE DE L'API
# ============================================================

if __name__ == "__main__":
    app.run(debug=True)
