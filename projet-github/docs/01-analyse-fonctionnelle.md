# 01 — Analyse fonctionnelle et non fonctionnelle

*Mini-projet ELK — Scénario A : plateforme e-commerce monitoring*

---

## 1. Présentation du projet

### 1.1 Contexte

Les systèmes d'information produisent un très grand nombre de logs : applications web, bases de données, API, serveurs, reverse proxy. Ces logs constituent une source d'information majeure pour détecter les incidents, analyser les performances, assurer la sécurité et suivre l'activité métier.

Dans l'entreprise cible, les logs sont aujourd'hui dispersés sur plusieurs serveurs. La recherche manuelle dans les fichiers texte fait perdre du temps, il n'existe pas d'alerting automatique et aucune visualisation des tendances n'est disponible.

### 1.2 Problématique

| Symptôme | Conséquence |
|---|---|
| Logs répartis sur plusieurs machines | Aucune vue centralisée |
| Recherche manuelle (`grep`, `tail`) | Diagnostic lent, erreur humaine |
| Absence d'alerting | Incident détecté tardivement par les utilisateurs |
| Absence de tableaux de bord | Aucune tendance ni KPI métier |
| Déploiement non standardisé | Environnements de dev/prod divergents |

### 1.3 Objectif

Concevoir et déployer une plateforme qui :

1. centralise la collecte des logs,
2. les indexe pour une recherche rapide (objectif : moins de 2 s),
3. propose des visualisations métier et techniques,
4. offre une interface web simple pour les équipes techniques et métiers,
5. se déploie facilement par conteneurisation (`docker compose up`).

### 1.4 Périmètre et scénario retenu

Le **scénario A (e-commerce)** est retenu : la plateforme traite plusieurs milliers de commandes par jour. Il génère des logs variés et volumineux, des indicateurs métier clairs et un cas d'alerting concret : le pic d'erreurs de paiement.

**Types de logs traités**

- Transactions : paiements, commandes, remboursements ;
- Erreurs applicatives : codes 404, 500, timeouts ;
- Comportement utilisateur : navigation, ajouts au panier, abandons ;
- Performance : temps de réponse API, latence base de données ;
- Fraude : tentatives de paiement suspectes, bots.

**Hors périmètre**

- Connexion à une vraie plateforme de vente (les logs sont simulés avec Faker) ;
- Facturation réelle et déploiement en production réelle.

---

## 2. Acteurs

| Acteur | Rôle | Responsabilités principales |
|---|---|---|
| Administrateur technique | Administration | Utilisateurs, rôles, règles d'alerte, configuration de la plateforme |
| Analyste / DevOps | Exploitation | Upload, recherche, diagnostic, réception des alertes |
| Responsable métier | Pilotage | Consultation des tableaux de bord et KPI |
| Système d'alerting | Acteur secondaire | Évaluation des règles et notifications email / webhook |

Le détail des acteurs, user stories, règles métier et cas d'utilisation figure dans `02-acteurs-user-stories-regles-cas.md`.

---

## 3. Besoins fonctionnels

Priorité : **M** = obligatoire (niveau de base, 15/20), **A** = avancé (jusqu'à 20/20), **S** = souhaitable.

| Réf. | Exigence | Prio. |
|---|---|---|
| F01 | Uploader des fichiers CSV, JSON ou TXT avec glisser-déposer, limite configurable (100 Mo) et barre de progression | M |
| F02 | Valider le format et le contenu (extension, colonnes CSV, syntaxe JSON) avec messages d'erreur clairs | M |
| F03 | Prévisualiser les 10 premières lignes avant injection | M |
| F04 | Déposer le fichier dans le dossier surveillé par Logstash et suivre le statut d'ingestion | M |
| F05 | Lister les fichiers uploadés (nom, date, taille, statut, nombre de logs) avec tri, pagination et filtres | M |
| F06 | Stocker les métadonnées des fichiers et l'historique des uploads dans MongoDB | M |
| F07 | Configurer Elasticsearch : index template `logs-*` avec mapping adapté (date, keyword, text, ip) | M |
| F08 | Créer au moins 2 pipelines Logstash (CSV et JSON) avec filtres, enrichissement et gestion des erreurs | M |
| F09 | Créer au moins 3 visualisations Kibana et 1 dashboard exportable en JSON | M |
| F10 | Page d'accueil : nombre total de logs, logs du jour, logs en erreur, nombre de fichiers, graphiques | M |
| F11 | Recherche texte libre avec filtres (niveau, service, plage de dates) et réinitialisation | M |
| F12 | Résultats en tableau (date, niveau, service, message), pagination à 50, tri, détail, export CSV | M |
| F13 | Sauvegarder l'historique des recherches dans MongoDB et le consulter dans une page dédiée | M |
| F14 | API REST : `/api/v1/logs`, `/logs/:id`, `/files`, `/stats` | M |
| F15 | Interface responsive (desktop, tablette, mobile) avec navigation et footer | M |
| F16 | Authentification et rôles (admin, analyste) | S |
| F17 | Cache Redis des requêtes Elasticsearch et limitation du nombre de requêtes | S |
| F18 | Documentation de l'API avec Swagger / OpenAPI | S |
| F19 | Module G — Alerting : règles (seuil, regex, fenêtre, gravité), worker, cooldown, notifications email et webhook, tableau de bord | A |
| F20 | Module H — Temps réel : WebSocket, compteurs live, page Live Logs avec pause et filtre, alertes visuelles | A |

### 3.1 Règles métier associées

1. Taille maximale d'un fichier : 100 Mo (configurable par `MAX_UPLOAD_MB`).
2. Un CSV doit contenir au moins `@timestamp`, `level`, `service`, `message`.
3. Une ligne invalide est ignorée et comptée dans `error_count`.
4. Un JSON doit être un objet ou un tableau d'objets valide.
5. Aucun numéro de carte bancaire ne doit être stocké (PCI-DSS) : masquage à l'upload.
6. Les IP et identifiants utilisateurs sont des données personnelles (RGPD) : rétention documentée.
7. Une règle d'alerte respecte un cooldown avant nouvelle notification.
8. Statuts d'un fichier : `uploaded` → `processing` → `indexed` | `error`.
9. Les rôles sont `admin` et `analyste` ; le responsable métier est en lecture seule.

---

## 4. Besoins non fonctionnels

| Critère | Exigence | Vérification |
|---|---|---|
| Performance | Logs visibles dans Elasticsearch en < 10 s après upload ; recherche < 2 s | Chronomètre sur 3 uploads et 10 recherches |
| Scalabilité | Services indépendants, worker d'alerting séparé, ajout possible de nœuds ES | `docker compose scale` et configuration ES |
| Disponibilité | Healthchecks Docker, redémarrage automatique, volumes de persistance | `docker compose ps`, redémarrage simulé |
| Fiabilité | Gestion des erreurs de parsing, relance des webhooks, messages explicites | Fichiers corrompus et webhook indisponible |
| Sécurité | Secrets dans `.env`, validation des fichiers, pas de PAN (PCI-DSS), RGPD | Revue du `.env.example`, tests de regex |
| Maintenabilité | Code commenté, tests unitaires > 70 %, README à jour, Git | `pytest --cov`, revue README |
| Portabilité | `docker compose up`, configuration par variables d'environnement | Test sur machine vierge |
| Utilisabilité | Interface claire et responsive, retour visuel upload/recherche | Tests desktop/tablette/mobile |
| Observabilité | Logs applicatifs structurés et endpoint `/health` | `curl /health` |

### 4.1 Sécurité et conformité

- Les secrets (mots de passe Elasticsearch, MongoDB, `SECRET_KEY`) ne sont jamais versionnés : seul `.env.example` est commité.
- La validation d'upload bloque les extensions non autorisées et les fichiers trop volumineux avant écriture disque.
- Une regex de masquage des numéros de carte est appliquée avant indexation (PCI-DSS).
- Les champs `client_ip` et `user_id` font l'objet d'une politique de rétention et sont documentés comme données personnelles (RGPD).

---

## 5. Contraintes techniques

| Domaine | Technologie imposée |
|---|---|
| Stack ELK | Elasticsearch 8.x, Logstash 8.x, Kibana 8.x |
| Conteneurisation | Docker 24.x, Docker Compose 2.x pour tous les services |
| Web | Flask 3.x (Flask-RESTful, Flask-Login, Jinja2) |
| NoSQL | MongoDB 7.x (métadonnées, historique, configurations), Redis 7.x (cache, sessions, file d'attente) |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js, DataTables.js |
| Optionnel | Nginx, Filebeat |
| Autres | Dockerfile `python:3.11-slim` exposant le port 8000, `.env.example` sans secrets, dépôt GitHub partagé avec l'encadrant |

---

## 6. Architecture générale

Neuf services dans un même réseau Docker `bridge` :

| Service | Rôle |
|---|---|
| webapp (Flask) | Interface web, API REST, validation et upload |
| logstash | Ingestion, transformation, envoi vers Elasticsearch |
| elasticsearch | Indexation et recherche |
| kibana | Visualisations et tableaux de bord |
| mongodb | Métadonnées, historique des recherches, règles d'alerte |
| redis | Cache, sessions, file d'attente, limitation de débit |
| worker d'alerting | Évaluation périodique et notifications (module G) |
| nginx (optionnel) | Reverse proxy |

**Flux principal** : l'utilisateur dépose un fichier dans la webapp, qui le valide, l'enregistre dans le dossier surveillé et ses métadonnées dans MongoDB. Logstash lit le fichier, le transforme et l'envoie à Elasticsearch. L'utilisateur consulte ensuite les logs via la recherche ou Kibana.

Le détail des diagrammes C4, de déploiement et de séquence figure dans `03-architecture-c4.md` et `04-sequences-et-modeles-donnees.md`.

---

## 7. Données et indicateurs

### 7.1 Champs principaux des logs

`@timestamp`, `log_type`, `level`, `service`, `message`, `order_id`, `user_id`, `product_id`, `payment_method`, `amount`, `status_code`, `response_time_ms`, `event`, `fraud_score`, `client_ip`, `file_id`.

### 7.2 KPI suivis

- Taux de conversion ;
- Taux d'abandon de panier ;
- Temps moyen de traitement des commandes ;
- Nombre d'erreurs par service ;
- Détection des pics de trafic.

### 7.3 Cas d'usage prioritaires

1. Alerter l'équipe technique en cas de pic d'erreurs de paiement ;
2. Analyser les parcours utilisateurs ;
3. Identifier les produits générant le plus d'erreurs.

---

## 8. Livrables

- Code source complet (dépôt Git) ;
- Analyse fonctionnelle et non fonctionnelle (5 à 8 pages) — **ce document** ;
- Architecture technique (8 à 12 pages) et maquettes (5 pages minimum) ;
- Documentation technique PDF (15 à 25 pages) ;
- Vidéo de démonstration ;
- Slides de présentation (15 à 20) ;
- README complet et `.env.example` ;
- Script de génération de données de test ;
- Exports Kibana (dashboards et visualisations).

---

## 9. Planning

Le projet est découpé en 6 phases d'une semaine, chacune se terminant par un jalon validé.

| Phase | Dates | Tâches principales | Jalon |
|---|---|---|---|
| S1 | 26/10 – 01/11 | Analyse, C4, séquences, modèles de données, wireframes | Architecture validée par l'encadrant |
| S2 | 02/11 – 08/11 | Docker Compose, Flask, Faker, premières données | Données visibles dans Kibana |
| S3 | 09/11 – 15/11 | Index template, pipelines, `/upload`, `/search`, API | Upload CSV < 10 s, recherche OK |
| S4 | 16/11 – 22/11 | Frontend, recherche, Kibana, début auth | Pages sans erreur JavaScript |
| S5 | 23/11 – 29/11 | Auth, cache, Swagger, modules G et H | Gel des fonctionnalités |
| S6 | 30/11 – 06/12 | Tests, documentation, slides, vidéo, nettoyage | Rendu du projet |

En cas de retard : priorité au niveau obligatoire, puis module G, puis module H.

---

## 10. Critères de recette

1. `docker compose up` démarre tous les services sans erreur.
2. L'upload d'un CSV réussit et les logs apparaissent dans Elasticsearch en moins de 10 secondes.
3. Une recherche avec filtres retourne des résultats corrects.
4. Les métadonnées des fichiers sont présentes dans MongoDB.
5. Le dashboard Kibana affiche les données et a été exporté.
6. Toutes les pages sont accessibles, responsive et sans erreur JavaScript.
7. Au moins 2 modules avancés fonctionnent en démonstration.
8. Le projet démarre sur une machine vierge en suivant le README.

---

## 11. Risques

| Risque | Solution prévue |
|---|---|
| Elasticsearch consomme trop de mémoire | Limiter le heap dans le `docker-compose`, prévoir 4 Go de RAM pour Docker |
| Retard sur les modules avancés | Prioriser le module G, réduire le module H si nécessaire |
| Architecture trop complexe | Validation par l'encadrant dès la fin de S1 |
| Données de test peu réalistes | Script Faker avec erreurs, fraude et pics de trafic |

---

## 12. Synthèse

Le scénario A apporte un cadre concret : des logs variés, des KPI métier et un cas d'alerting démontrable. Les exigences obligatoires couvrent l'ensemble de la chaîne upload → indexation → recherche → visualisation. Les modules G (alerting) et H (temps réel) constituent le niveau avancé, traité après le gel des fonctionnalités de base.
