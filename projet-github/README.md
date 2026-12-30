# ELK E-Commerce Monitoring — Mini-projet

Plateforme de centralisation, d'indexation, de recherche et de visualisation des logs e-commerce.

## Livrable unique — PDF cumulatif

Ouvre [`LIVRABLES-S1-S2-S3-S4-S5-S6.pdf`](LIVRABLES-S1-S2-S3-S4-S5-S6.pdf). **Rien n'est effacé** : le PDF grandit à chaque sprint.

- **PARTIE 1 — SPRINT 1** (chapitres 0 à 6) : analyse, architecture, wireframes, validation
- **PARTIE 2 — SPRINT 2** (chapitre 7) : Docker, Flask, données
- **PARTIE 3 — SPRINT 3** (chapitre 8) : backend, API, pipelines Logstash
- **PARTIE 4 — SPRINT 4** (chapitre 9) : pages Bootstrap, Chart.js, Kibana
- **PARTIE 5 — SPRINT 5** (chapitre 10) : auth Redis, Swagger, alerting, WebSocket
- **PARTIE 6 — SPRINT 6** (chapitres 11 à 13) : tests, slides, checklist de rendu
- **ANNEXE** (chapitre 14) : guide pour répondre aux questions du professeur

Les anciennes versions du PDF sont conservées dans le dossier.

## Scénario retenu

**Scénario A — plateforme e-commerce** (commandes, paiements, navigation, erreurs, fraude).
Voir [`docs/00-scenario-A-et-repo.md`](docs/00-scenario-A-et-repo.md).

## Stack

| Brique | Technologie |
|---|---|
| Logs | Elasticsearch 8.x, Logstash 8.x, Kibana 8.x |
| Conteneurs | Docker 24.x, Docker Compose 2.x |
| Web / API | Flask 3.x, Flask-RESTful, Flask-Login, Jinja2 |
| Données | MongoDB 7.x, Redis 7.x |
| Front | HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js, DataTables.js |
| Python | 3.11 (image `python:3.11-slim`, port 8000) |

## Démarrage rapide (une fois le code des sprints suivants écrit)

```bash
cp .env.example .env
docker compose up --build
```

- Webapp : http://localhost:8000
- Kibana : http://localhost:5601
- Elasticsearch : http://localhost:9200

## Structure du dépôt

```
.
├── app.py                        # Webapp Flask + blueprints
├── config.py                     # Configuration .env centralisée
├── Dockerfile                    # python:3.11-slim, port 8000
├── docker-compose.yml            # 6 services, réseau bridge, 5 volumes
├── requirements.txt
├── elasticsearch/                # index-template.json
├── kibana/                       # index-pattern.ndjson
├── logstash/                     # pipeline + configuration
├── templates/                    # pages Jinja2 (base, accueil, upload, recherche, ...)
├── static/                       # css/app.css et js/app.js
├── services/                     # clients Elasticsearch, MongoDB, Redis
├── routes/                       # upload.py, search.py, api.py, pages.py
├── worker/                       # alerting_worker.py (module G)
├── tests/                        # tests pytest
├── scripts/                      # generate_logs.py (Faker)
├── docs/                         # Livrables d'analyse et d'architecture
│   ├── 00-scenario-A-et-repo.md
│   ├── 01-analyse-fonctionnelle.md
│   ├── 02-acteurs-user-stories-regles-cas.md
│   ├── 03-architecture-c4.md
│   ├── 04-sequences-et-modeles-donnees.md
│   ├── 05-wireframes.md
│   ├── validation-architecture.md
│   ├── 10-sprint2-setup-infrastructure.md
│   ├── 20-sprint3-backend.md
│   ├── 30-guide-questions-professeur.md
│   ├── 40-sprint4-frontend-kibana.md
│   ├── 50-sprint5-avance.md
│   ├── 60-sprint6-tests-finalisation.md
│   ├── 61-slides-soutenance.md
│   ├── 62-checklist-rendu.md
│   └── openapi.yaml              # documentation Swagger
├── wireframes/                   # 5 maquettes HTML autonomes
├── LIVRABLES-S1-S2-S3-S4-S5-S6.pdf # PDF cumulatif explicatif (49 pages)
├── .env.example
├── .gitignore
└── README.md
```

## État d'avancement

| Sprint | Tickets | État |
|---|---|---|
| S1 — Analyse et conception | ELK-3 → ELK-8 | Livrables produits |
| S2 — Setup et infrastructure | ELK-10 → ELK-15 | Docker Compose, Flask, Faker et données générés |
| S3 — Backend | ELK-17 → ELK-22 | API `/upload`, `/search`, `/api/v1` et pipelines Logstash |
| S4 — Frontend et Kibana | ELK-24 → ELK-29 | 7 pages Jinja2, Chart.js, upload, recherche, dashboard Kibana |
| S5 — Fonctionnalités avancées | ELK-31 → ELK-36 | Auth Redis, Swagger, alerting, WebSocket |
| S6 — Tests et finalisation | ELK-38 → ELK-41 | 16 tests, slides, checklist, PDF final |

## Publication sur GitHub

Le dépôt local est initialisé. Pour le publier :

```bash
git remote add origin https://github.com/<ton-compte>/elk-ecommerce-monitoring.git
git branch -M main
git push -u origin main
```

## Auteur

Dhahri Rayen — projet encadré, 6 semaines.
