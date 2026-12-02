"""Génère la table de référence (ventes fictives « Cuisine & Co », 2025) : la vérité que le pipeline doit retrouver."""
import random, datetime as dt, csv, os
random.seed(42)
cats = {"Casseroles": (49, 21), "Couteaux": (35, 14), "Petit électro": (89, 52), "Ustensiles": (12, 4.5), "Vaisselle": (28, 11)}
regions = ["Île-de-France", "Auvergne-Rhône-Alpes", "Occitanie", "Nouvelle-Aquitaine", "Hauts-de-France"]
canaux = ["Site web", "Marketplace", "Boutique"]
weights = [0.8, 0.8, 0.9, 1.0, 1.0, 0.9, 0.8, 0.7, 1.0, 1.1, 1.4, 1.7]  # saisonnalité fictive
rows = []
for m in range(12):
    for _ in range(int(24 * weights[m])):
        d = dt.date(2025, m + 1, random.randint(1, 28))
        c = random.choices(list(cats), weights=[3, 2, 2, 5, 3])[0]
        p, k = cats[c]
        rows.append((d, c, random.choice(regions), random.choices(canaux, weights=[5, 2, 3])[0],
                     random.randint(1, 4 if c != "Ustensiles" else 8), round(p * random.uniform(0.92, 1.08), 2), round(k * random.uniform(0.95, 1.05), 2)))
rows.sort(key=lambda r: r[0])
os.makedirs("reference", exist_ok=True)
with open("reference/ventes_reference.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["date", "categorie", "region", "canal", "quantite", "prix_unitaire", "cout_unitaire"])
    for d, c, r, ca, q, p, k in rows: w.writerow([d.isoformat(), c, r, ca, q, p, k])
