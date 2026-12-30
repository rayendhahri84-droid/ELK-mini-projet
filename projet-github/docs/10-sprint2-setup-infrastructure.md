# Sprint 2 — Setup et infrastructure

## Ce que j'ai fait, et pourquoi

Ce sprint transforme l'architecture théorique du Sprint 1 en un environnement réellement démarrable. L'idée est simple : **un seul fichier `docker compose up` doit lancer toute la plateforme**. Chaque fichier créé ci-dessous répond à un ticket Jira précis.

| Ticket | Fichier(s) | Explication simple |
|---|---|---|
| ELK-10 | `requirements.txt`, `Dockerfile`, `.env.example`, arborescence `scripts/`, `logstash/`, `elasticsearch/`, `kibana/`, `docs/`, `wireframes/` | J'ai organisé le dépôt comme un vrai projet Python et j'ai séparé les dépendances, la configuration et les livrables. `.env.example` est un modèle : il montre les variables nécessaires sans jamais contenir de secret réel. |
| ELK-11 | `docker-compose.yml` (services `elasticsearch` et `kibana`) | J'ai déclaré Elasticsearch en nœud unique avec 512 Mo de heap et Kibana branché dessus. Les deux services ont un healthcheck : Compose attend qu'Elasticsearch soit vraiment prêt avant de lancer Kibana. |
| ELK-12 | `docker-compose.yml` (services `logstash`, `mongodb`, `redis`, réseau `elk-network`, volumes) + `logstash/pipeline/logstash.conf` + `logstash/config/logstash.yml` | Logstash lit les fichiers déposés dans le volume `watched`, MongoDB stocke les métadonnées et Redis sert de cache. Les cinq volumes nommés évitent de perdre les données quand on redémarre les conteneurs. |
| ELK-13 | `app.py`, `Dockerfile` | La webapp Flask écoute sur le port 8000, répond « Hello World » sur `/`, expose `/health` pour Docker et un `/api/v1/stats` provisoire qui sera branché à Elasticsearch au Sprint 3. |
| ELK-14 | `scripts/generate_logs.py` | Ce script fabrique 200 logs e-commerce réalistes (transactions, erreurs, navigation, performance, fraude) et les écrit en CSV **et** en JSON. Il utilise Faker dans le conteneur et possède un repli aléatoire pour tourner même sans dépendance installée. |
| ELK-15 | `elasticsearch/index-template.json`, `kibana/index-pattern.ndjson`, `data/logs_transactions.csv`, `data/logs_events.json` | Le template `logs-*` définit le mapping des champs (date, keyword, text, ip). L'index pattern Kibana pointe sur `logs-*` avec `@timestamp` comme champ temporel. Les données générées sont prêtes à être injectées. |

## Commandes pour vérifier chez toi

```bash
cd C:\Users\cha\ChaProjects\ELK-Mini-Projet
copy .env.example .env
python scripts/generate_logs.py -n 200
docker compose config
docker compose up --build
```

Ensuite :

- Webapp : http://localhost:8000
- Santé de l'app : http://localhost:8000/health
- Elasticsearch : http://localhost:9200
- Kibana : http://localhost:5601

## Contrôles déjà effectués ici

- `docker compose config` : **OK** — la syntaxe du fichier Compose est valide et toutes les variables sont résolues.
- `python -m py_compile app.py scripts/generate_logs.py` : **OK**.
- Validation JSON du template Elasticsearch et des 200 logs générés : **OK**.
- Génération réelle : `data/logs_transactions.csv` (36 913 octets) et `data/logs_events.json` (99 957 octets).

## Ce qui n'a pas pu être fait ici

Je n'ai pas lancé `docker compose up` : même si Docker est installé, le démon n'est pas démarré dans cet environnement. La validation s'arrête donc à la syntaxe et aux fichiers générés. Le jalon « données visibles dans Kibana » se vérifiera chez toi après le lancement.

## Lien avec les exigences du cahier des charges

| Exigence | Prise en charge |
|---|---|
| F07 — index template `logs-*` | `elasticsearch/index-template.json` |
| F08 — pipelines Logstash (base) | `logstash/pipeline/logstash.conf` (S3 ajoutera CSV/JSON détaillés) |
| F15 — base responsive | Structure Flask/Jinja2 préparée, pages au Sprint 4 |
| Contraintes techniques | `python:3.11-slim`, port 8000, `.env.example`, Docker Compose 2.x |
| Jalon S2 | README + script de données + données prêtes à injector |

## Ce que cela prépare

Le Sprint 3 viendra brancher `app.py` sur Elasticsearch/MongoDB/Redis, remplacer le pipeline Logstash basique par deux pipelines CSV et JSON complets, et ajouter les routes `/upload` et `/search`. Rien dans ce sprint n'est jeté : les volumes et le réseau restent identiques.
