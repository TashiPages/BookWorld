--Produire un fichier schema_final.sql 



--TABLE 1 : VENTES DETAILLEES
CREATE TABLE IF NOT EXISTS sales (
    order_id TEXT PRIMARY KEY,
    order_date DATE,
    country_code TEXT,
    channel_code TEXT,
    book_name TEXT,
    category_name TEXT,
    quantity INTEGER,
    price_eur REAL,
    revenue_eur REAL
);


--TABLE 2 : AGREGATION DES VENTES PAR PAYS

CREATE TABLE IF NOT EXISTS sales_by_country (
    country_code TEXT PRIMARY KEY,
    country_name TEXT NOT NULL,
    total_orders INTEGER,
    total_quantity INTEGER,
    total_revenue_gbp REAL,
    total_revenue_eur REAL
);