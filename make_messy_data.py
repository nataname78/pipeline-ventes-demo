"""Fabrique 3 exports de ventes volontairement désordonnés à partir de la table de référence.

Les 286 ventes de référence sont conservées intactes (juste mal présentées) ; on AJOUTE des lignes
invalides. Le pipeline doit donc retrouver exactement la référence et rejeter exactement les ajouts.
Données fictives (boutique « Cuisine & Co »).
"""
import random, csv
import pandas as pd

import os; os.makedirs("raw", exist_ok=True)
random.seed(7)
ref = pd.read_csv("reference/ventes_reference.csv", parse_dates=["date"])

VAR_CAT = lambda c: random.choice([c, c.upper(), c.lower(), " " + c + " ", c.replace("é", "e").replace("É", "E")])
VAR_REG = lambda r: random.choice([r, r.upper(), r.lower(), r.replace("Î", "I").replace("é", "e").replace("ô", "o"), " " + r])

def eur(x, style):  # prix mal formatés
    return {0: f"{x:.2f}".replace(".", ","), 1: f"{x:.2f}".replace(".", ",") + " €", 2: f"{x:.2f}"}[style]

# --- Source 1 : site web (CSV ; séparateur point-virgule, dates jj/mm/aaaa, virgule décimale)
web = ref[ref.canal == "Site web"]
rows = [[d.strftime("%d/%m/%Y"), VAR_CAT(c), VAR_REG(r), q, eur(p, random.choice([0, 1])), eur(k, 0)]
        for d, c, r, q, p, k in zip(web.date, web.categorie, web.region, web.quantite, web.prix_unitaire, web.cout_unitaire)]
# --- Source 2 : marketplace (Excel ; autres noms de colonnes, vraies dates, nombres)
mk = ref[ref.canal == "Marketplace"]
mk_rows = [[d.to_pydatetime(), VAR_CAT(c), VAR_REG(r), q, p, k]
           for d, c, r, q, p, k in zip(mk.date, mk.categorie, mk.region, mk.quantite, mk.prix_unitaire, mk.cout_unitaire)]
# --- Source 3 : boutique (CSV , ; dates ISO ou jj-mm-aaaa mélangées)
bt = ref[ref.canal == "Boutique"]
bt_rows = [[d.strftime(random.choice(["%Y-%m-%d", "%d-%m-%Y"])), VAR_CAT(c), VAR_REG(r), q, eur(p, 2), eur(k, 2)]
           for d, c, r, q, p, k in zip(bt.date, bt.categorie, bt.region, bt.quantite, bt.prix_unitaire, bt.cout_unitaire)]

# --- défauts AJOUTÉS (le pipeline doit les écarter, avec un motif)
dup_web = random.sample(rows, 8)            # doublons exacts (double export)
dup_bt = random.sample(bt_rows, 4)
rows += dup_web; bt_rows += dup_bt
rows += [["15/03/2025", "TEST", "Occitanie", 1, "0,00", "0,00"],            # ligne de test
         ["02/06/2025", "Vaisselle", "Occitanie", "", "28,10", "10,90"],   # quantité manquante
         ["09/09/2025", "Couteaux", "Hauts-de-France", -3, "48,90", "20,80"],  # quantité négative
         ["12/12/2026", "Casseroles", "Île-de-France", 2, "49,00", "21,00"]]  # date hors période
bt_rows += [["2025-04-04", "Ustensiles", "", 2, "12.10", "4.50"],            # région manquante
            ["2025-07-19", "Petit électro", "Occitanie", 1, "n/a", "52.00"],  # prix illisible
            ["31/02/2025", "Vaisselle", "Nouvelle-Aquitaine", 2, "28.00", "11.00"]]  # date impossible
mk_rows += [[None, "Couteaux", "Occitanie", 1, 49.0, 14.0],                  # date manquante
            [mk_rows[0][0], "Cuillère magique", "Occitanie", 2, 10.0, 4.0]]   # catégorie inconnue
random.shuffle(rows); random.shuffle(mk_rows); random.shuffle(bt_rows)

with open("raw/ventes_site_web.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Date", "Catégorie", "Région", "Qté", "Prix unitaire", "Coût unitaire"])
    w.writerows(rows); f.write(";;;;;\n")                                    # ligne vide en fin de fichier
with open("raw/ventes_boutique.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["date", "categorie", "region", "quantite", "prix", "cout"])
    w.writerows(bt_rows)
pd.DataFrame(mk_rows, columns=["date_commande", "famille", "zone", "qte", "prix_ht", "cout_ht"]).to_excel("raw/ventes_marketplace.xlsx", index=False)
print(len(rows), len(mk_rows), len(bt_rows))
