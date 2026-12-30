# Checklist de rendu final

Coche chaque ligne avant de déposer le projet.

## Code et dépôt

- [x] `git init` fait sur `main`
- [x] 7 commits (S1, S1-PDF, S2, S3, S4, S5, S6)
- [x] `.gitignore` exclut `.env`, `__pycache__`, `*.pyc`, données lourdes si besoin
- [x] `.env.example` ne contient aucun secret réel
- [x] `README.md` explique le démarrage et la structure
- [ ] `git remote add origin <URL GitHub>` puis `git push -u origin main` (action personnelle)

## Tests

- [x] 16 tests pytest écrits dans `tests/`
- [ ] `pip install -r requirements.txt && pytest` exécuté sur ta machine
- [ ] `docker compose up --build` : 7 conteneurs en `healthy`
- [ ] Upload d'un CSV puis recherche : résultat visible
- [ ] Import de `kibana/dashboard.ndjson` et dashboard affiché

## Interface

- [ ] Accueil : 4 KPI et 2 graphiques visibles
- [ ] Upload : progression et aperçu des 10 lignes
- [ ] Recherche : filtres, pagination, détail, export CSV
- [ ] Historique : onglets recherches et uploads
- [ ] Alertes : règles et alertes
- [ ] Live : logs en direct avec pause et filtre
- [ ] Responsive vérifié à 375 px, 768 px et 1440 px

## Livrables

- [x] PDF cumulatif avec une page séparateur par sprint
- [x] Chapitre « Guide pour répondre au professeur »
- [x] Documentation Swagger `docs/openapi.yaml`
- [x] Slides de soutenance `docs/61-slides-soutenance.md`
- [ ] Signature de `docs/validation-architecture.md` par l'encadrant
- [ ] Vidéo de démonstration enregistrée

## Jira

- [x] 6 Epics créés
- [x] 34 Stories créées avec points, priorités, labels et parents
- [x] Stories réparties dans les 6 sprints
- [x] Chaque sprint activé puis clos, tickets passés en Done avec commentaire
- [ ] Sprint 6 clos après le dernier contrôle (fait par l'agent en fin de session)

## Commandes utiles

```bash
git status
git log --oneline
docker compose ps
docker compose logs -f alert-worker
pytest
```
