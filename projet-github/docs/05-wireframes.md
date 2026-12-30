# 05 — Wireframes des 5 pages

Les maquettes sont livrées en HTML autonome dans `wireframes/`. Elles peuvent être ouvertes dans un navigateur puis importées comme écrans dans Figma pour la mise en forme définitive.

| # | Page | Fichier | Contenu |
|---|---|---|---|
| 1 | Accueil | `wireframes/01-accueil.html` | 4 KPI (total, jour, erreurs, fichiers), 2 graphiques, derniers logs, iframe Kibana |
| 2 | Upload | `wireframes/02-upload.html` | Drag & drop, barre de progression, aperçu 10 lignes, fichiers récents |
| 3 | Recherche | `wireframes/03-recherche.html` | Filtres (texte, niveau, service, dates), tableau paginé, détail d'un log, export CSV |
| 4 | Historique | `wireframes/04-historique.html` | Onglets recherches / uploads, relance d'une recherche |
| 5 | Alertes | `wireframes/05-alertes.html` | Règles, canaux email/webhook, cooldown, alertes déclenchées |

Ouvrir `wireframes/index.html` pour accéder aux cinq écrans.

## Convention de design

- Palette : fond `#f5f6f8`, en-tête `#1f2d3d`, accent `#1f6feb`.
- Bootstrap 5 en implémentation finale ; les maquettes utilisent un CSS minimal équivalent.
- Navigation identique sur les 5 pages : Accueil, Upload, Recherche, Historique, Alertes, Déconnexion.
- Responsive prévu : grille 4 colonnes sur desktop, 2 sur tablette, 1 sur mobile.
- Retour visuel obligatoire pendant upload et recherche (barre de progression, état de chargement).

## Correspondance avec les exigences

| Exigence | Maquette |
|---|---|
| F01, F02, F03, F04 | `02-upload.html` |
| F05, F13 | `04-historique.html` |
| F10 | `01-accueil.html` |
| F11, F12 | `03-recherche.html` |
| F15 | Toutes (navigation et grille responsive) |
| F19 | `05-alertes.html` |
