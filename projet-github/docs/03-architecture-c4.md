# 03 — Architecture générale (modèle C4) et déploiement Docker

## 1. Principes

- Une seule plateforme, neuf conteneurs, un réseau Docker `bridge` unique.
- Séparation des responsabilités : webapp, ingestion, stockage, recherche, visualisation, alerting.
- Toute la configuration passe par des variables d'environnement (`.env`), jamais par des secrets versionnés.
- Persistance des données par volumes Docker nommés.
- Healthchecks et redémarrage automatique sur tous les services critiques.

## 2. Niveau 1 — Contexte système

```mermaid
C4Context
    title Contexte — plateforme ELK E-Commerce Monitoring

    Person(admin, "Administrateur technique", "Gère utilisateurs, alertes et configuration")
    Person(analyste, "Analyste / DevOps", "Upload, recherche, diagnostic")
    Person(metier, "Responsable métier", "Consulte KPI et tableaux de bord")
    Person(encadrant, "Encadrant", "Valide l'architecture et les livrables")

    System(elk, "ELK E-Commerce Monitoring", "Centralise, indexe, recherche et visualise les logs e-commerce")

    System_Ext(faker, "Script Faker", "Génère des logs CSV/JSON simulés")
    System_Ext(mail, "Serveur SMTP", "Notifications email")
    System_Ext(webhook, "Webhook externe", "Notifications Slack/Teams")

    Rel(analyste, elk, "Upload, recherche, diagnostic")
    Rel(admin, elk, "Configuration et alertes")
    Rel(metier, elk, "Consulte les KPI")
    Rel(encadrant, elk, "Valide les jalons")
    Rel(faker, elk, "Fournit les logs de test")
    Rel(elk, mail, "Envoie alertes")
    Rel(elk, webhook, "Envoie alertes")
```

## 3. Niveau 2 — Conteneurs

```mermaid
C4Container
    title Conteneurs — vue d'ensemble

    Person(user, "Utilisateur", "Analyste, admin ou métier")

    Container_Boundary(platform, "Plateforme ELK (réseau Docker bridge)") {
        Container(webapp, "webapp (Flask)", "Python 3.11-slim :8000", "Interface web, API REST, validation et upload")
        Container(logstash, "logstash", "Logstash 8.x :5044/9600", "Parsing CSV/JSON, enrichissement, envoi ES")
        Container(es, "elasticsearch", "Elasticsearch 8.x :9200", "Indexation et recherche des logs")
        Container(kibana, "kibana", "Kibana 8.x :5601", "Visualisations et dashboards")
        Container(mongo, "mongodb", "MongoDB 7.x :27017", "Métadonnées, historique, règles d'alerte")
        Container(redis, "redis", "Redis 7.x :6379", "Cache, sessions, file d'attente, rate limiting")
        Container(worker, "worker d'alerting", "Python 3.11", "Évalue les règles et notifie")
        Container(nginx, "nginx (optionnel)", "Nginx :80", "Reverse proxy")
    }

    ContainerDb(esdata, "Volume elasticsearch-data", "Données indexées")
    ContainerDb(mongodata, "Volume mongodb-data", "Métadonnées")
    ContainerDb(watched, "Volume watched", "Fichiers déposés")

    Rel(user, nginx, "HTTPS/HTTP")
    Rel(nginx, webapp, "Proxy :8000")
    Rel(webapp, watched, "Dépose le fichier")
    Rel(logstash, watched, "Surveille le dossier")
    Rel(logstash, es, "Envoie les documents")
    Rel(webapp, es, "Recherche et stats")
    Rel(webapp, mongo, "Métadonnées et historique")
    Rel(webapp, redis, "Cache et sessions")
    Rel(es, esdata, "Persistance")
    Rel(mongo, mongodata, "Persistance")
    Rel(worker, es, "Requêtes d'évaluation")
    Rel(worker, mongo, "Lit les règles")
    Rel(worker, redis, "File d'attente et cooldown")
    Rel(kibana, es, "Visualisation")
```

## 4. Niveau 3 — Composants de la webapp

```mermaid
C4Component
    title Composants — webapp Flask

    Container(webapp, "webapp Flask", "Python 3.11", "Application web et API")
    Container(es, "Elasticsearch", "Recherche")
    Container(mongo, "MongoDB", "Métadonnées")
    Container(redis, "Redis", "Cache/sessions")
    Container(logstash, "Logstash", "Ingestion")

    Component(routes, "Routes web", "Jinja2 + Bootstrap", "Accueil, upload, recherche, historique, alertes")
    Component(api, "API REST /api/v1", "Flask-RESTful", "logs, logs/:id, files, stats")
    Component(upload, "Service d'upload", "Python", "Validation, aperçu, copie dans watched")
    Component(search, "Service de recherche", "Python", "Requêtes ES, filtres, historisation")
    Component(auth, "Authentification", "Flask-Login", "Rôles admin/analyste, sessions Redis")
    Component(alertui, "Interface alertes", "JavaScript", "Règles et tableau de bord")
    Component(ws, "WebSocket", "Flask-SocketIO", "Compteurs et Live Logs")

    Rel(routes, upload, "Utilise")
    Rel(routes, search, "Utilise")
    Rel(routes, alertui, "Utilise")
    Rel(api, search, "Utilise")
    Rel(upload, mongo, "Écrit métadonnées")
    Rel(upload, logstash, "Dépose fichier")
    Rel(search, es, "Interroge")
    Rel(search, mongo, "Historise")
    Rel(auth, redis, "Sessions")
    Rel(search, redis, "Cache")
    Rel(ws, es, "Flux temps réel")
```

## 5. Déploiement Docker

```mermaid
flowchart TB
    subgraph Host["Machine hôte (min. 4 Go RAM pour Docker)"]
        subgraph Net["Réseau bridge : elk-network"]
            NGINX["nginx:80 (optionnel)"]
            WEB["webapp:8000<br/>python:3.11-slim"]
            LS["logstash:5044 / 9600"]
            ES["elasticsearch:9200"]
            KB["kibana:5601"]
            MG["mongodb:27017"]
            RD["redis:6379"]
            WK["worker d'alerting"]
        end
        V1[("volume elasticsearch-data")]
        V2[("volume mongodb-data")]
        V3[("volume redis-data")]
        V4[("volume watched")]
    end

    USER[Utilisateur] --> NGINX --> WEB
    NGINX --> KB
    WEB --> V4
    LS --> V4
    LS --> ES
    WEB --> ES
    WEB --> MG
    WEB --> RD
    KB --> ES
    WK --> ES
    WK --> MG
    WK --> RD
    ES --> V1
    MG --> V2
    RD --> V3
```

### 5.1 Ports exposés

| Service | Port interne | Port hôte |
|---|---|---|
| webapp | 8000 | 8000 |
| elasticsearch | 9200 | 9200 |
| kibana | 5601 | 5601 |
| logstash | 5044 / 9600 | 5044 / 9600 |
| mongodb | 27017 | 27017 (développement) |
| redis | 6379 | 6379 (développement) |
| nginx | 80 | 80 (optionnel) |

### 5.2 Volumes et persistance

| Volume | Contenu |
|---|---|
| `elasticsearch-data` | Index `logs-*` et templates |
| `mongodb-data` | Collections `files`, `searches`, `alert_rules`, `alerts`, `users` |
| `redis-data` | Sessions et cache (persistance RDB) |
| `watched` | Fichiers uploadés en attente d'ingestion |

### 5.3 Healthchecks

| Service | Commande |
|---|---|
| webapp | `curl -f http://localhost:8000/health` |
| elasticsearch | `curl -f http://localhost:9200/_cluster/health` |
| mongodb | `mongosh --eval db.adminCommand('ping')` |
| redis | `redis-cli ping` |
| logstash | `curl -f http://localhost:9600/_node/stats` |

Politique : `restart: unless-stopped`, `depends_on` avec conditions `service_healthy` pour les dépendances critiques.

## 6. Décisions d'architecture

| Décision | Justification |
|---|---|
| Index `logs-*` avec template | Mapping unique pour tous les types de logs, évolutif par alias |
| Deux pipelines Logstash séparés (CSV / JSON) | Parsing spécifique et gestion d'erreurs distincte |
| Worker d'alerting dédié | Découplage de la webapp, évaluation périodique indépendante |
| Redis pour cache + sessions + cooldown | Faible latence, structures adaptées (TTL, listes, sets) |
| MongoDB pour métadonnées | Schéma flexible pour historique et règles d'alerte |
| Kibana intégré par iframe dans l'app | Réutilisation des dashboards sans duplication de graphs |
| Nginx optionnel | Reverse proxy et terminaison TLS si déploiement exposé |

## 7. Validation attendue

- [x] Périmètre et services identifiés
- [x] Flux upload → Logstash → Elasticsearch décrit
- [x] Volumes et healthchecks définis
- [ ] Signature de validation de l'encadrant (voir `validation-architecture.md`)
