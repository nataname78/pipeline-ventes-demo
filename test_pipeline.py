import pandas as pd
from pipeline import run, parse_nombre, parse_date, cle

def test_retrouve_exactement_la_reference(tmp_path):
    prop, rej, rap = run(out=tmp_path)
    ref = pd.read_csv("reference/ventes_reference.csv")
    cols = ["date", "categorie", "region", "canal", "quantite", "prix_unitaire", "cout_unitaire"]
    a = prop[cols].sort_values(cols).reset_index(drop=True)
    b = ref[cols].sort_values(cols).reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_dtype=False)

def test_chiffres_cles(tmp_path):
    _, _, rap = run(out=tmp_path)
    assert rap["lignes_propres"] == 286
    assert rap["ca_total"] == 28441.29 and rap["marge_totale"] == 15164.66

def test_chaque_rejet_a_un_motif(tmp_path):
    _, rej, rap = run(out=tmp_path)
    assert rej["motif"].notna().all() and len(rej) == 21
    assert rej["motif"].value_counts()["doublon exact"] == 12

def test_aucune_ligne_perdue(tmp_path):
    _, rej, rap = run(out=tmp_path)
    lues = sum(s["lignes_lues"] - s["lignes_vides"] for s in rap["sources"].values())
    assert lues == rap["lignes_propres"] + rap["lignes_rejetees"]

def test_formats():
    assert parse_nombre("12,17 €") == 12.17 and parse_nombre("n/a") is None
    assert parse_date("31/02/2025", ["%d/%m/%Y"]) is None
    assert cle("  ÎLE-de-France ") == "ile-de-france"
