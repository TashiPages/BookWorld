--EXTRACTION DES PAYS - Filtre : uniquement les pays présents dans le fichier de ventes
SELECT *
FROM countries
WHERE country_code IN ('ES', 'FR', 'IT', 'DE', 'BE', 'NL', 'PT', 'IE');


--EXTRACTION DES CANAUX
SELECT *
FROM channels;


--EXTRACTION DES REGLES
SELECT *
FROM category_rules;
