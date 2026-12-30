# Sprint 6 — Tests et finalisation

## Ce que j'ai fait, et pourquoi

Ce dernier sprint verrouille la qualité : **on vérifie que tout ce qui a été fait fonctionne encore ensemble**, puis on prépare la soutenance et le rendu.

| Ticket | Fichier(s) | Explication simple |
|---|---|---|
| ELK-38 | `tests/test_api.py`, `tests/test_services.py`, `pytest.ini`, `requirements.txt` | J'ai écrit 16 tests : pages HTML, santé, refus d'extension, upload valide, recherche en repli, statistiques en repli, endpoints d'alertes, compteur live, hachage des mots de passe, construction des requêtes Elasticsearch, clé de cache et générateur de logs. Les tests unitaires n'ont besoin d'aucun service externe. |
| ELK-39 | `LIVRABLES-S1-S2-S3-S4-S5-S6.pdf`, `docs/openapi.yaml`, `README.md` | Le PDF cumulatif est la documentation technique : il contient les 6 sprints, les schémas C4, les modèles de données, les commandes et le guide du professeur. Il dépasse les 15 pages demandées. La doc Swagger complète l'API. |
| ELK-40 | `docs/61-slides-soutenance.md`, `docs/30-guide-questions-professeur.md` | J'ai préparé 15 slides avec le texte à dire, le déroulé de la démo et le plan de répétition pour une présentation de 20 minutes. Le guide des 20 questions sert pour les réponses après l'exposé. |
| ELK-41 | `README.md`, `.env.example`, `.gitignore`, `docker-compose.yml`, `docs/62-checklist-rendu.md` | Nettoyage final : aucun secret dans Git, tous les services ont un healthcheck et un `restart`, les volumes sont nommés, la checklist de rendu liste chaque vérification à faire avant de déposer le projet. |

## Comment lancer les tests

```bash
pip install -r requirements.txt
pytest
```

Résultat attendu : 16 tests réussis sans Docker (les tests unitaires et les repli des routes sont isolés). Les tests d'intégration complète se font avec `docker compose up --build` puis ouverture des pages.

## Matrice de tests

| Niveau | Ce qui est couvert | Fichier |
|---|---|---|
| Unitaire | hash PBKDF2, requêtes ES, clé de cache, générateur | `tests/test_services.py` |
| API | `/health`, `/`, `/upload`, `/logs`, `/stats`, `/alerts`, `/live/stats` | `tests/test_api.py` |
| Interface | 8 pages HTML rendues sans erreur | `tests/test_api.py` |
| Navigateur | responsive 375 px / 768 px / 1440 px, démo manuelle | `docs/62-checklist-rendu.md` |
| Intégration | `docker compose up`, import Kibana, upload puis recherche | `docs/62-checklist-rendu.md` |

## Ce qui reste à faire par toi (actions externes)

1. Lancer `docker compose up --build` sur ta machine et confirmer les 7 conteneurs en healthy.
2. Importer `kibana/dashboard.ndjson` dans Kibana.
3. Créer le dépôt GitHub et pousser (`git remote add origin ...` puis `git push -u origin main`).
4. Remplir `.env` avec tes vraies valeurs (SMTP, webhook) sans le committer.
5. Faire signer `docs/validation-architecture.md` par l'encadrant.
6. Enregistrer la vidéo de démonstration et répéter les 20 minutes.

## Bilan

Les 6 sprints du cahier des charges sont réalisés : 34 stories, 158 story points, tous les tickets `ELK-3` à `ELK-41` passés en Done au fur et à mesure, et un PDF cumulatif qui explique chaque choix.
