# Sprint 4 — Frontend et Kibana

## Ce que j'ai fait, et pourquoi

Ce sprint rend le projet **visible**. Le Sprint 3 fournissait des routes JSON ; ici je crée les pages que l'utilisateur ouvre réellement. J'ai transformé les 5 maquettes HTML du Sprint 1 en vrais templates Jinja2 qui appellent l'API.

| Ticket | Fichier(s) | Explication simple |
|---|---|---|
| ELK-24 | `templates/base.html`, `templates/index.html`, `static/css/app.css`, `routes/pages.py` | `base.html` contient la barre de navigation et le layout Bootstrap identique sur toutes les pages. La page d'accueil affiche 4 statistiques prises dans `/api/v1/stats`. Le CSS ajoute la grille responsive et la zone de dépôt. |
| ELK-25 | `static/js/app.js` (fonction `loadDashboard`), `templates/index.html` | `loadDashboard()` remplit les 4 KPI, dessine 2 graphiques avec Chart.js (courbe de volume et camembert des niveaux) et affiche les 5 derniers logs dans un tableau. |
| ELK-26 | `templates/upload.html`, `app.js` (`setupUpload`, `uploadFile`) | Le dépôt par glisser-déposer envoie le fichier avec `XMLHttpRequest` pour afficher un vrai pourcentage de progression. Après réponse, l'aperçu des 10 lignes et la liste des fichiers récents s'affichent. |
| ELK-27 | `templates/search.html`, `app.js` (`setupSearch`, `showDetail`, `exportCSV`) | Le formulaire envoie les filtres à `/api/v1/logs`. Les résultats sont paginés par 50, un bouton « Détail » ouvre une modale avec le JSON complet, et « Exporter CSV » télécharge les résultats courants. |
| ELK-28 | `kibana/dashboard.ndjson` | J'ai exporté 3 visualisations et un tableau de bord : volume par jour, erreurs par service, répartition du score de fraude. Le fichier `.ndjson` s'importe dans Kibana via *Stack Management → Saved Objects → Import*. |
| ELK-29 | `templates/kibana.html`, `templates/live.html`, `templates/alerts.html`, `routes/pages.py` | La page Kibana intègre le dashboard par iframe. Les pages Alertes et Live ont leur structure et appellent déjà les endpoints ; le module fonctionnel arrivera au Sprint 5. Les tests responsive sont préparés dans le CSS (`@media max-width:576px`). |

## Circuit d'une page vers les données

```
navigateur  --GET / -->  Flask routes/pages.py --> templates/base.html + index.html
                                      |
                                      +-- JS app.js --GET /api/v1/stats--> Elasticsearch + MongoDB
                                      +-- JS app.js --GET /api/v1/logs --> Elasticsearch (cache Redis)
                                      +-- JS app.js --POST /api/v1/upload -> webapp -> watched/
```

## Commandes pour vérifier

```bash
docker compose up --build
# Ouvrir http://localhost:8000 puis les onglets Upload, Recherche, Historique, Kibana
# Importer kibana/dashboard.ndjson dans Kibana (http://localhost:5601)
```

Contrôles effectués ici : compilation Python de tous les fichiers, validation de `docker compose config`, correction du test d'accueil pour la page HTML. Le rendu visuel final doit être vérifié dans le navigateur (aucun navigateur installé dans cet environnement).

## Lien avec les exigences

| Exigence | Prise en charge |
|---|---|
| F09, F10, F15 | `templates/base.html`, `static/css/app.css` (responsive Bootstrap 5) |
| F01–F04 | `templates/upload.html` + `app.js` |
| F11, F12 | `templates/search.html` + `setupSearch()` |
| F16 | `templates/history.html` + `loadSearches()` |
| F19 | `templates/alerts.html` |
| F10 | `kibana/dashboard.ndjson` + `templates/kibana.html` |

## Ce que cela prépare

Le Sprint 5 branchera les pages Alertes et Live sur un worker d'alerting et un flux temps réel. Les pages existent déjà : il suffira de remplir les endpoints `/api/v1/alert-rules`, `/api/v1/alerts` et la socket WebSocket.
