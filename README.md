# Pipeline de nettoyage de ventes (démo)

Trois exports de ventes **fictifs** et volontairement désordonnés (boutique « Cuisine & Co », 2025) sont lus,
nettoyés, contrôlés et dédoublonnés par `pipeline.py`, puis alimentent un tableau de bord Excel (non inclus dans ce dépôt).

| Source | Format | Défauts |
|---|---|---|
| `raw/ventes_site_web.csv` | CSV `;`, dates jj/mm/aaaa, virgule décimale, « 12,17 € » | doublons, libellés en MAJUSCULES, quantité manquante/négative, date hors période, ligne de test, ligne vide |
| `raw/ventes_marketplace.xlsx` | Excel, autres noms de colonnes | date manquante, catégorie inconnue, libellés variables |
| `raw/ventes_boutique.csv` | CSV `,`, dates ISO ou jj-mm-aaaa mélangées | doublons, région manquante, prix illisible, date impossible (31/02) |

## Lancer
```
pip install pandas openpyxl pytest
python make_reference.py    # table de référence (la vérité à retrouver)
python make_messy_data.py   # fabrique les 3 exports sales (graine fixe)
python pipeline.py          # écrit outputs/ventes_propres.csv, rejets.csv, rapport_qualite.json
python -m pytest -q
```

## Résultat (vérifié)
- **286 ventes propres**, identiques à la table de référence (`reference/ventes_reference.csv` (générée par `make_reference.py`)) : test automatique.
- **21 lignes rejetées** : 12 doublons exacts + 9 lignes invalides, chacune écrite dans `outputs/rejets.csv` avec son motif.
- Aucune ligne perdue en silence : lues = propres + rejetées (test).
- Chiffres clés de la base propre : CA 28 441,29 €, marge 15 164,66 € (53,3 %), 286 commandes. Un tableau de bord Excel recalculé à partir d'elle (930 formules, 0 erreur) donne les mêmes chiffres.

## Limites
- Données fictives, fabriquées avec des défauts connus : la démo montre la méthode, pas le résultat sur des fichiers réels.
- Sur de vrais fichiers, il faut d'abord regarder les défauts réels (ils sont rarement ceux prévus) et décider avec le client quoi faire des lignes rejetées.
- Règles de nettoyage adaptées à ce cas (catégories, régions, période 2025) ; à reparamétrer pour un autre client.
- Les rendus Excel ont été contrôlés avec LibreOffice, pas dans Excel.
