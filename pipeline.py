"""Pipeline de nettoyage des ventes : 3 exports désordonnés -> une table propre + un journal des rejets.

Étapes : 1 lire  2 harmoniser les colonnes  3 convertir (dates, nombres)  4 normaliser les libellés
5 contrôler  6 dédoublonner  7 écrire (propre, rejets, rapport de qualité).
Aucune ligne n'est supprimée en silence : chaque rejet est écrit avec son motif.
"""
import json, sys, unicodedata
from datetime import datetime
from pathlib import Path
import pandas as pd

RAW, OUT = Path("raw"), Path("outputs")
PERIODE = (pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31"))
CATEGORIES = ["Casseroles", "Couteaux", "Petit électro", "Ustensiles", "Vaisselle"]
REGIONS = ["Auvergne-Rhône-Alpes", "Hauts-de-France", "Île-de-France", "Nouvelle-Aquitaine", "Occitanie"]
# Sources : fichier, lecteur, correspondance des noms de colonnes -> noms communs, format de date
SOURCES = {
    "site_web":    dict(file="ventes_site_web.csv", read=lambda p: pd.read_csv(p, sep=";", dtype=str, keep_default_na=False),
                        cols={"Date": "date", "Catégorie": "categorie", "Région": "region", "Qté": "quantite", "Prix unitaire": "prix_unitaire", "Coût unitaire": "cout_unitaire"},
                        date_formats=["%d/%m/%Y"], canal="Site web"),
    "marketplace": dict(file="ventes_marketplace.xlsx", read=lambda p: pd.read_excel(p),
                        cols={"date_commande": "date", "famille": "categorie", "zone": "region", "qte": "quantite", "prix_ht": "prix_unitaire", "cout_ht": "cout_unitaire"},
                        date_formats=[], canal="Marketplace"),
    "boutique":    dict(file="ventes_boutique.csv", read=lambda p: pd.read_csv(p, dtype=str, keep_default_na=False),
                        cols={"date": "date", "categorie": "categorie", "region": "region", "quantite": "quantite", "prix": "prix_unitaire", "cout": "cout_unitaire"},
                        date_formats=["%Y-%m-%d", "%d-%m-%Y"], canal="Boutique"),
}

def cle(s):  # "  Île-de-France " -> "ile-de-france"
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().strip().lower()
    return " ".join(s.split())
REF_CAT = {cle(c): c for c in CATEGORIES}
REF_REG = {cle(r): r for r in REGIONS}

def parse_date(v, formats):
    if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() in ("", "NaT", "nan"):
        return None
    if isinstance(v, (pd.Timestamp, datetime)):
        return pd.Timestamp(v).normalize()
    for f in formats:
        try:
            return pd.Timestamp(datetime.strptime(str(v).strip(), f))
        except ValueError:
            pass
    return None

def parse_nombre(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).replace("€", "").replace(" ", "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None

def run(raw=RAW, out=OUT):
    out.mkdir(exist_ok=True)
    propres, rejets, rapport = [], [], {"sources": {}}
    for nom, s in SOURCES.items():
        df = s["read"](raw / s["file"]).rename(columns=s["cols"])
        n_lues = len(df)
        # ligne entièrement vide (fin de fichier) : ignorée, comptée à part
        vide = df.apply(lambda r: all(str(x).strip() in ("", "nan", "NaT", "None") for x in r), axis=1)
        df = df[~vide]
        for i, r in df.iterrows():
            brut = {k: r[k] for k in s["cols"].values()}
            motif = None
            d = parse_date(r["date"], s["date_formats"])
            q, p, k = parse_nombre(r["quantite"]), parse_nombre(r["prix_unitaire"]), parse_nombre(r["cout_unitaire"])
            cat, reg = REF_CAT.get(cle(r["categorie"])), REF_REG.get(cle(r["region"]))
            if cle(r["categorie"]) == "test": motif = "ligne de test"
            elif d is None: motif = "date manquante ou impossible"
            elif not (PERIODE[0] <= d <= PERIODE[1]): motif = "date hors période 2025"
            elif cat is None: motif = "catégorie inconnue"
            elif reg is None: motif = "région manquante ou inconnue"
            elif q is None: motif = "quantité manquante"
            elif q <= 0 or q != int(q): motif = "quantité négative ou nulle"
            elif p is None or p <= 0: motif = "prix illisible ou nul"
            elif k is None or k < 0: motif = "coût illisible"
            if motif:
                rejets.append({"source": nom, "ligne_fichier": int(i) + 2, "motif": motif, **{c: str(v) for c, v in brut.items()}})
            else:
                propres.append({"date": d, "categorie": cat, "region": reg, "canal": s["canal"], "quantite": int(q), "prix_unitaire": round(p, 2), "cout_unitaire": round(k, 2), "source": nom, "ligne_fichier": int(i) + 2})
        rapport["sources"][nom] = {"lignes_lues": n_lues, "lignes_vides": int(vide.sum())}
    prop = pd.DataFrame(propres)
    cles = ["date", "categorie", "region", "canal", "quantite", "prix_unitaire", "cout_unitaire"]
    dup = prop.duplicated(cles, keep="first")
    for _, r in prop[dup].iterrows():
        rejets.append({"source": r["source"], "ligne_fichier": r["ligne_fichier"], "motif": "doublon exact", **{c: str(r[c]) for c in cles}})
    prop = prop[~dup].sort_values(["date", "canal", "categorie", "region", "quantite", "prix_unitaire"]).reset_index(drop=True)
    prop["date"] = prop["date"].dt.strftime("%Y-%m-%d")
    prop["ca"] = (prop.quantite * prop.prix_unitaire).round(2)
    prop["marge"] = (prop.ca - prop.quantite * prop.cout_unitaire).round(2)
    prop.drop(columns=["source", "ligne_fichier"]).to_csv(out / "ventes_propres.csv", index=False)
    rej = pd.DataFrame(rejets)
    rej.to_csv(out / "rejets.csv", index=False)
    rapport.update({"lignes_propres": len(prop), "lignes_rejetees": len(rej),
                    "rejets_par_motif": rej["motif"].value_counts().to_dict(),
                    "ca_total": round(float(prop.ca.sum()), 2), "marge_totale": round(float(prop.marge.sum()), 2)})
    (out / "rapport_qualite.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    return prop, rej, rapport

if __name__ == "__main__":
    prop, rej, rap = run()
    print(json.dumps(rap, ensure_ascii=False, indent=2))
