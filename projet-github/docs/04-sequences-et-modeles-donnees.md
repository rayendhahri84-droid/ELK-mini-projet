# 04 — Diagrammes de séquence et modèles de données

## 1. Séquence — Upload et indexation d'un fichier CSV

```mermaid
sequenceDiagram
    actor A as Analyste
    participant W as webapp Flask
    participant M as MongoDB
    participant F as Volume watched
    participant L as Logstash
    participant E as Elasticsearch

    A->>W: POST /api/v1/upload (fichier.csv)
    W->>W: Vérifie extension, taille <= 100 Mo
    W->>W: Valide colonnes et masque les PAN
    W-->>A: Aperçu des 10 premières lignes
    A->>W: Confirme l'injection
    W->>F: Copie le fichier
    W->>M: Insert files {status: processing}
    W-->>A: 202 Accepted + file_id
    L->>F: Détecte le nouveau fichier
    L->>L: Parse CSV, filtre, enrichit
    L->>E: Bulk index logs-*
    E-->>L: Résultat (indexed / errors)
    L->>E: Refresh de l'index
    W->>E: Vérifie le nombre de documents (file_id)
    W->>M: Update files {status: indexed, log_count}
    W-->>A: Statut "indexé" visible dans l'historique
```

## 2. Séquence — Recherche avec filtres et historisation

```mermaid
sequenceDiagram
    actor A as Analyste
    participant W as webapp Flask
    participant R as Redis
    participant E as Elasticsearch
    participant M as MongoDB

    A->>W: GET /search?q=timeout&level=ERROR&from=...&to=...
    W->>W: Construit la requête ES
    W->>R: GET cache:search:<hash>
    alt Cache hit
        R-->>W: Résultats
    else Cache miss
        W->>E: Search logs-* (query + filters)
        E-->>W: Hits + agrégations
        W->>R: SETEX cache:search:<hash> 300s
    end
    W->>M: Insert searches {user, filters, nb_results, date}
    W-->>A: Tableau paginé (50) + graphiques
    A->>W: Clic sur un log
    W->>E: GET document by id
    E-->>W: Log complet
    W-->>A: Panneau de détail
```

## 3. Séquence — Évaluation d'une règle d'alerte

```mermaid
sequenceDiagram
    participant K as Worker d'alerting
    participant M as MongoDB
    participant E as Elasticsearch
    participant R as Redis
    participant S as SMTP
    participant H as Webhook

    loop Toutes les 30 s
        K->>M: Lit alert_rules actives
        M-->>K: Règles (seuil, regex, fenêtre, gravité)
        K->>E: Count erreurs paiement sur la fenêtre
        E-->>K: Nombre + échantillon
        alt Seuil dépassé ET cooldown écoulé
            K->>R: SET alert:cooldown:<rule> TTL
            K->>M: Insert alerts {rule, severity, count}
            K->>S: Email d'alerte
            K->>H: POST webhook JSON
            S-->>K: 200 OK (ou relance)
            H-->>K: 200 OK (ou relance)
        else Cooldown actif
            K->>K: Ignore la notification
        end
    end
```

## 4. Séquence — Live Logs (WebSocket, module H)

```mermaid
sequenceDiagram
    actor A as Analyste
    participant W as webapp Flask
    participant S as SocketIO
    participant E as Elasticsearch

    A->>W: Ouvre /live
    W->>S: Connexion WebSocket
    loop Toutes les 2 s
        S->>E: Search les logs des 2 dernières secondes
        E-->>S: Nouveaux logs
        S-->>A: push counters + lignes de log
    end
    A->>S: Pause / filtre niveau
    S-->>A: Flux suspendu ou filtré
```

---

## 5. Modèle de données — Elasticsearch

### 5.1 Index template `logs-*`

```json
{
  "index_patterns": ["logs-*"],
  "priority": 100,
  "settings": {
    "number_of_shards": 1,
    "number_of_replicas": 0,
    "refresh_interval": "1s",
    "index.mapping.total_fields.limit": 2000
  },
  "mappings": {
    "properties": {
      "@timestamp":     { "type": "date", "format": "strict_date_optional_time||epoch_millis" },
      "log_type":       { "type": "keyword" },
      "level":          { "type": "keyword" },
      "service":        { "type": "keyword" },
      "message":        { "type": "text", "fields": { "keyword": { "type": "keyword", "ignore_above": 256 } } },
      "order_id":       { "type": "keyword" },
      "user_id":        { "type": "keyword" },
      "product_id":     { "type": "keyword" },
      "payment_method": { "type": "keyword" },
      "amount":         { "type": "scaled_float", "scaling_factor": 100 },
      "status_code":    { "type": "integer" },
      "response_time_ms": { "type": "integer" },
      "event":          { "type": "keyword" },
      "fraud_score":    { "type": "float" },
      "client_ip":      { "type": "ip" },
      "file_id":        { "type": "keyword" }
    }
  }
}
```

### 5.2 Exemple de document

```json
{
  "@timestamp": "2026-10-27T14:32:10Z",
  "log_type": "transaction",
  "level": "ERROR",
  "service": "payment-api",
  "message": "Payment declined for order 48213",
  "order_id": "ORD-48213",
  "user_id": "USR-1029",
  "payment_method": "card",
  "amount": 149.99,
  "status_code": 500,
  "response_time_ms": 812,
  "event": "payment_failed",
  "fraud_score": 0.12,
  "client_ip": "192.168.10.42",
  "file_id": "ELK-15"
}
```

---

## 6. Modèle de données — MongoDB

Base : `elk_monitoring`.

### 6.1 Collection `files`

```json
{
  "_id": "ObjectId",
  "name": "transactions_2026-10-27.csv",
  "upload_date": "ISODate",
  "size_bytes": 204800,
  "format": "csv",
  "status": "indexed",
  "log_count": 1500,
  "error_count": 3,
  "uploaded_by": "accountId",
  "watched_path": "/app/watched/transactions_2026-10-27.csv"
}
```

Index : `{ name: 1, upload_date: -1 }`, `{ status: 1 }`.

### 6.2 Collection `searches`

```json
{
  "_id": "ObjectId",
  "user": "accountId",
  "query": "timeout",
  "filters": { "level": "ERROR", "service": "payment-api", "from": "...", "to": "..." },
  "nb_results": 42,
  "created_at": "ISODate"
}
```

Index : `{ user: 1, created_at: -1 }`.

### 6.3 Collection `alert_rules`

```json
{
  "_id": "ObjectId",
  "name": "payment_error_spike",
  "enabled": true,
  "condition": { "field": "message", "regex": "payment.*declined", "threshold": 20, "window_seconds": 300 },
  "severity": "critical",
  "cooldown_seconds": 900,
  "channels": ["email", "webhook"],
  "created_by": "accountId"
}
```

### 6.4 Collection `alerts`

```json
{
  "_id": "ObjectId",
  "rule_id": "ObjectId",
  "triggered_at": "ISODate",
  "count": 27,
  "severity": "critical",
  "sample_logs": ["ORD-48213", "ORD-48216"],
  "notified": true
}
```

### 6.5 Collection `users`

```json
{
  "_id": "accountId",
  "display_name": "Dhahri Rayen",
  "role": "admin",
  "created_at": "ISODate"
}
```

---

## 7. Modèle de données — Redis

| Clé | Type | TTL | Usage |
|---|---|---|---|
| `session:<sid>` | Hash | 24 h | Sessions Flask-Login |
| `cache:search:<sha256>` | String (JSON) | 300 s | Résultats de recherche |
| `cache:stats` | String (JSON) | 60 s | KPI de l'accueil |
| `ratelimit:<user>:<minute>` | String (compteur) | 60 s | Limitation de débit |
| `alert:cooldown:<rule_id>` | String | `cooldown_seconds` | Anti-spam d'alertes |
| `alert:queue` | Liste | — | File d'attente des notifications |

---

## 8. Correspondance avec les exigences

| Exigence | Livrable ci-dessus |
|---|---|
| F06, F13 | Collections `files`, `searches` |
| F07 | Index template `logs-*` |
| F11, F12 | Séquence de recherche et cache Redis |
| F14 | API REST décrite dans l'architecture C4 |
| F17 | Clés Redis `cache:*` et `ratelimit:*` |
| F19 | Séquence d'alerting et collections `alert_rules`, `alerts` |
| F20 | Séquence WebSocket |
