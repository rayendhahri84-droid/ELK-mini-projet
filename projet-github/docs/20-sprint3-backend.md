# Sprint 3 — Backend

## Ce que j'ai fait, et pourquoi

Ce sprint branche l'application sur les trois services d'infrastructure et ouvre les routes que le frontend utilisera au Sprint 4. L'idée : **l'upload dépose un fichier, Logstash l'indexe, la recherche le retrouve, et l'API expose tout le reste**.

| Ticket | Fichier(s) | Explication simple |
|---|---|---|
| ELK-17 | `config.py`, `services/es_client.py`, `services/mongo_client.py`, `services/redis_client.py` | J'ai regroupé toutes les connexions dans un dossier `services/`. `config.py` lit le `.env` une seule fois. Elasticsearch construit les requêtes et les stats, MongoDB enregistre les fichiers et les recherches, Redis met en cache les résultats et limite le débit. |
| ELK-18 | `logstash/pipeline/csv.conf` | Pipeline dédié aux transactions CSV : lecture avec en-tête, conversion des nombres, date ISO, enrichissement `payment_incident` / `normal`, et erreurs de parsing écrites dans un fichier séparé au lieu de perdre la ligne. |
| ELK-19 | `logstash/pipeline/json.conf` | Pipeline dédié aux JSON (erreurs, navigation, fraude). Il classe les événements avec `fraud_suspected`, `application_error` ou `navigation` selon le contenu. L'ancien pipeline unique du Sprint 2 a été remplacé par ces deux fichiers. |
| ELK-20 | `routes/upload.py` | `POST /api/v1/upload` vérifie l'extension et la taille (100 Mo), masque les numéros de carte, montre les 10 premières lignes, copie le fichier dans le volume `watched` et enregistre ses métadonnées dans MongoDB. Réponse : `202 Accepted`. |
| ELK-21 | `routes/search.py` | `GET /api/v1/logs` accepte `q`, `level`, `service`, `from`, `to`, `page`, `size`. La requête passe par le cache Redis (5 minutes) avant d'atteindre Elasticsearch, puis l'historique est enregistré dans MongoDB. |
| ELK-22 | `routes/api.py`, `app.py` | Ajout de `GET /api/v1/files`, `GET /api/v1/stats` et `GET /api/v1/logs/<id>`. `app.py` enregistre les trois blueprints et garde `/` et `/health`. |

## Contrôles effectués ici

- `python -m py_compile` sur tous les nouveaux fichiers Python : **OK**
- Syntaxe des deux pipelines Logstash : fichiers créés dans `logstash/pipeline/` et chargés automatiquement par le conteneur (dossier monté en lecture seule)
- Tests écrits dans `tests/test_api.py` : santé, accueil, refus d'extension, upload valide, repli quand les services sont arrêtés

> Les tests n'ont pas pu être exécutés ici car Flask et pytest ne sont pas installés sur la machine hôte. Ils le seront dans le conteneur (`requirements.txt`) et au Sprint 6 avec la couverture.

## Circuit complet

```
utilisateur
   | POST /api/v1/upload
   v
webapp (validation + masquage PAN)
   | fichier dans /app/watched
   v
Logstash csv.conf / json.conf
   | index logs-YYYY.MM.DD
   v
Elasticsearch <---- webapp (GET /api/v1/logs, /stats, /logs/:id)
   |                 ^
   |                 | cache Redis (5 min)
   v                 |
Kibana            MongoDB (fichiers + historique)
```

## Lien avec les exigences

| Exigence | Prise en charge |
|---|---|
| F01–F04 | `routes/upload.py` |
| F06 | `services/mongo_client.py` (`files`) |
| F07 | `elasticsearch/index-template.json` + `services/es_client.py` |
| F08 | `logstash/pipeline/csv.conf` et `json.conf` |
| F11–F12 | `routes/search.py` (pagination 50, filtres, tri par date) |
| F13 | `services/mongo_client.py` (`searches`) |
| F14 | `routes/api.py` (logs, logs/:id, files, stats) |
| F17 | `services/redis_client.py` (cache + rate limit) |

## Ce que cela prépare

Le Sprint 4 consommera ces routes depuis les pages Bootstrap/Chart.js. Aucune URL ne changera : les maquettes du Sprint 1 pointent déjà vers `/api/v1/upload`, `/api/v1/logs` et `/api/v1/stats`.
