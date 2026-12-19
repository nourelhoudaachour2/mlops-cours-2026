# ADR-0002 — Fixer le seuil de décision par le coût métier et non à 0,5

- **Statut :** accepté
- **Date :** 2026-12-19
- **Auteur(s) :** @nourelhoudaachour2
- **Relu par :** @Mohamed-Amine-Mrad
- **Périmètre :** socle (Lab 1, entraînement ; Lab 4, API)
- **Liens :** `dataset.yaml` (matrice de coûts), `src/train.py`, `model-card/model-card.md`

## Contexte

Accorder un crédit à un mauvais payeur (faux négatif) coûte 5, refuser un bon payeur (faux
positif) coûte 1 (`dataset.yaml`). Avec un seuil à 0,5, le modèle laisse passer trop de mauvais
payeurs. Le modèle est entraîné avec `class_weight="balanced"`, ce qui gonfle les probabilités
de la classe `bad`.

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| Seuil 0,5 | Simple, habituel | Ignore les coûts : trop de faux négatifs |
| Seuil théorique 1/6 (C_FP / (C_FP + C_FN)) | Minimise le coût si les probabilités sont calibrées | Faux ici : les poids de classes décalent les probabilités |
| Seuil corrigé des poids de classes | Minimise le coût avec notre entraînement | Dépend du ratio de classes du jeu d'entraînement |

## Décision

Nous utilisons le seuil corrigé : `C_FP·k / (C_FP·k + C_FN)` avec `k = 560 / 240` (bons /
mauvais payeurs du jeu d'entraînement), soit 0,3182. Il est calculé dans `src/train.py`,
loggé dans MLflow (`decision_threshold`) et embarqué dans les métadonnées du modèle servi.
Sur le jeu de test (200 demandes), le champion v13 coûte 105, contre 140 en refusant tout et
300 en acceptant tout (model card).

## Conséquences

- **Positives :** le seuil vient de `dataset.yaml`, rien n'est écrit en dur ; il voyage avec
  le modèle jusqu'à l'API (`/metadata`).
- **Négatives / dette acceptée :** taux de refus élevé (58,5 %) et précision de 44 % : on
  refuse beaucoup de bons payeurs pour éviter les mauvais.
- **Vérification :** `/metadata` de l'API affiche `threshold: 0.3182` ; la gate de promotion
  compare le coût métier du challenger à celui du champion.
