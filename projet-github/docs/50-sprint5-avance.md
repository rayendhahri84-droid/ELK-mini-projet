# Sprint 5 — Fonctionnalités avancées

## Ce que j'ai fait, et pourquoi

Ce sprint ajoute les deux modules avancés du cahier des charges et la sécurité. L'idée : **savoir qui utilise la plateforme, prévenir quand quelque chose tourne mal, et voir les logs vivre en direct**.

| Ticket | Fichier(s) | Explication simple |
|---|---|---|
| ELK-31 | `routes/auth.py`, `templates/login.html`, `requirements.txt` (redis) | Les utilisateurs sont dans MongoDB avec un mot de passe haché (PBKDF2 + sel). À la connexion, un token aléatoire est créé et stocké dans Redis avec une expiration d'une heure. Le décorateur `require_role` protège les routes selon le rôle (admin, analyste, métier). |
| ELK-32 | `services/redis_client.py` (Sprint 3), `docs/openapi.yaml` | Le cache des requêtes Elasticsearch existe depuis le Sprint 3 (clé SHA-256 des paramètres, TTL 5 min). J'ajoute maintenant la documentation Swagger : 15 routes décrites avec leurs paramètres et réponses dans `docs/openapi.yaml`. |
| ELK-33 | `services/alert_service.py` (fonctions `init_rules`, `list_rules`, `create_rule`, `toggle_rule`) | 3 règles par défaut sont insérées dans MongoDB : pic d'erreurs de paiement, score de fraude élevé, ralentissement API. On peut en créer d'autres via `POST /api/v1/alert-rules` et les activer/désactiver. |
| ELK-34 | `services/alert_service.py` (`evaluate_rules`, `notify`), `worker/alerting_worker.py`, `docker-compose.yml` (`alert-worker`) | Le worker tourne dans son propre conteneur et vérifie les règles toutes les 30 s. Si un seuil est dépassé, il compte dans Elasticsearch, respecte un cooldown de 900 s dans Redis, envoie un email et/ou un webhook, et écrit l'alerte dans MongoDB. La page `alerts.html` affiche le résultat. |
| ELK-35 | `app.py` (route `/ws/logs`), `static/js/app.js` (`setupLive`), `routes/api.py` (`/api/v1/live/stats`) | Une connexion WebSocket pousse le dernier log dès qu'il change. Un compteur Redis `live:count` indique combien de logs ont été envoyés. Si le WebSocket n'est pas disponible, la page retombe automatiquement sur un polling HTTP de 2 s. |
| ELK-36 | `templates/live.html`, `templates/alerts.html` (Sprint 4), `app.js` (`setupLive`, `loadAlerts`) | La page Live Logs affiche les logs reçus avec pause, filtre par niveau et compteur. La page Alertes affiche les règles et les alertes déclenchées avec les canaux utilisés. |

## Circuit de l'alerte

```
worker (toutes les 30 s)
  | lit les règles dans MongoDB
  | compte les occurrences dans Elasticsearch (fenêtre 5 ou 10 min)
  | seuil dépassé ?
  |   oui -> cooldown Redis 900 s -> email + webhook -> alerte dans MongoDB
  |                                      |
  |                                      v
  |                            page /alerts (API /api/v1/alerts)
```

## Circuit du temps réel

```
Elasticsearch --(polling 2 s)--> websocket /ws/logs --> navigateur /live
                                        |
                                        +--> Redis live:count --> /api/v1/live/stats
```

## Pour vérifier chez toi

```bash
docker compose up --build
# Créer un compte : POST /api/v1/register {"username":"admin","password":"admin123","role":"admin"}
# Se connecter : POST /api/v1/login
# Ouvrir http://localhost:8000/login puis /live et /alerts
# Voir la doc Swagger : docs/openapi.yaml
```

Contrôles effectués ici : compilation Python de tous les fichiers, validation `docker compose config` avec le nouveau service `alert-worker`. Les notifications réelles nécessitent les variables `SMTP_HOST` et `WEBHOOK_URL` dans `.env` ; sans elles, le worker enregistre quand même l'alerte avec `notified: false`.

## Lien avec les exigences

| Exigence | Prise en charge |
|---|---|
| F18 — authentification et rôles | `routes/auth.py`, `templates/login.html` |
| F17 — cache Redis | `services/redis_client.py` + `docs/openapi.yaml` |
| F19 — alerting | `services/alert_service.py`, `worker/alerting_worker.py` |
| F20 — temps réel | `/ws/logs`, `templates/live.html` |
| Cooldown / webhook | `ALERT_COOLDOWN`, `WEBHOOK_URL`, `notify()` |

## Ce que cela prépare

Le Sprint 6 ajoutera les tests de non-régression, la documentation finale, les slides et la vidéo de démonstration, puis vérifiera le démarrage sur machine vierge.
