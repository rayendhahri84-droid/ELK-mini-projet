# 02 — Acteurs, user stories, règles métier et cas d'utilisation

## 1. Acteurs

| Acteur | Rôle | Responsabilités |
|---|---|---|
| Administrateur technique | Gestion de la plateforme | Comptes et rôles, règles d'alerte, configuration Elasticsearch/Logstash, supervision |
| Analyste / DevOps | Exploitation des logs | Upload de fichiers, recherche, diagnostic d'incidents, réception des alertes |
| Responsable métier | Pilotage | Consultation des tableaux de bord et KPI : conversion, abandon, erreurs |
| Système d'alerting | Acteur secondaire | Évalue les règles et envoie notifications email/webhook |

## 2. User stories

### US-01 — Uploader un fichier (Analyste)
**En tant qu'** analyste, **je veux** déposer un fichier CSV/JSON/TXT par glisser-déposer **afin de** rendre ses logs consultables rapidement.

Critères d'acceptation :
- Extension acceptée : `.csv`, `.json`, `.txt` ; taille max configurable (100 Mo par défaut).
- Barre de progression affichée pendant le transfert.
- Format et contenu validés avant injection (colonnes CSV, syntaxe JSON).
- Les 10 premières lignes sont prévisualisées.
- Le fichier est déposé dans le dossier surveillé par Logstash et son statut est suivi.

### US-02 — Rechercher un log (Analyste)
**En tant qu'** analyste, **je veux** rechercher en texte libre avec filtres **afin de** diagnostiquer un incident en moins de 2 secondes.

Critères d'acceptation :
- Filtres : niveau, service, plage de dates.
- Bouton de réinitialisation des filtres.
- Résultats paginés par 50, triables, avec détail et export CSV.

### US-03 — Consulter les KPI (Responsable métier)
**En tant que** responsable métier, **je veux** voir les 4 indicateurs sur l'accueil **afin de** suivre l'activité sans requête technique.

Critères d'acceptation : total des logs, logs du jour, logs en erreur, nombre de fichiers, graphiques de synthèse.

### US-04 — Configurer une alerte (Administrateur)
**En tant qu'** administrateur, **je veux** créer une règle de seuil sur les erreurs de paiement **afin d'être prévenu en cas de pic**.

Critères d'acceptation : seuil, regex, fenêtre, gravité, cooldown, canal email ou webhook.

### US-05 — Recevoir une alerte (Analyste)
**En tant qu'** analyste, **je veux** recevoir une notification et voir l'alerte dans un tableau de bord **afin de** réagir immédiatement.

### US-06 — Voir les logs en direct (Analyste)
**En tant qu'** analyste, **je veux** une page Live Logs avec pause et filtre **afin de** surveiller une montée en charge.

### US-07 — Consulter l'historique (Analyste)
**En tant qu'** analyste, **je veux** retrouver mes recherches et mes uploads **afin de** reprendre une investigation.

## 3. Règles métier

| Réf. | Règle |
|---|---|
| BR-01 | Un fichier dépasse 100 Mo est refusé avec un message explicite. |
| BR-02 | Un CSV doit contenir au moins les colonnes `@timestamp`, `level`, `service`, `message`. |
| BR-03 | Une ligne CSV invalide est ignorée et comptabilisée dans `error_count` du fichier. |
| BR-04 | Un JSON doit être un objet ou un tableau d'objets ; sinon le fichier est rejeté. |
| BR-05 | Aucun numéro de carte bancaire ne doit apparaître dans les logs (PCI-DSS) : masquage par regex à l'upload. |
| BR-06 | Les IP et identifiants utilisateurs sont traités comme données personnelles (RGPD) : durée de rétention documentée. |
| BR-07 | Une règle d'alerte ne notifie plus qu'une fois par fenêtre de cooldown. |
| BR-08 | Les rôles sont `admin` et `analyste` ; le responsable métier a un accès en lecture seule aux tableaux de bord. |
| BR-09 | Le statut d'un fichier passe `uploaded` → `processing` → `indexed` ou `error`. |
| BR-10 | Une recherche est historisée dans MongoDB avec l'utilisateur, la date et les filtres. |

## 4. Cas d'utilisation

```mermaid
flowchart LR
    A[Administrateur technique] --> UC1[Gérer les utilisateurs]
    A --> UC2[Configurer les alertes]
    A --> UC3[Superviser la plateforme]
    B[Analyste / DevOps] --> UC4[Uploader un fichier]
    B --> UC5[Rechercher des logs]
    B --> UC6[Diagnostiquer un incident]
    B --> UC7[Recevoir une alerte]
    C[Responsable métier] --> UC8[Consulter les KPI]
    D[Système d'alerting] --> UC9[Évaluer les règles]
    D --> UC10[Envoyer une notification]
    UC9 --> UC2
    UC9 --> UC10
    UC10 --> UC7
    UC4 --> UC5
    UC5 --> UC6
```

### Scénario principal — Upload et indexation

1. L'analyste sélectionne un fichier CSV.
2. La webapp valide l'extension, la taille et les colonnes.
3. La webapp affiche un aperçu des 10 premières lignes.
4. L'analyste confirme l'injection.
5. La webapp copie le fichier dans le dossier surveillé et crée les métadonnées dans MongoDB (`processing`).
6. Logstash détecte le fichier, applique le pipeline CSV et envoie les documents à Elasticsearch.
7. La webapp met le statut à `indexed` avec le nombre de logs.
8. L'analyste voit les logs dans la recherche et dans Kibana.

### Scénario alternatif — Format invalide

3a. La syntaxe JSON est invalide → message d'erreur précis avec numéro de ligne, fichier non déposé, statut `error`.

### Scénario d'alerte — Pic d'erreurs de paiement

1. Le worker interroge Elasticsearch toutes les 30 secondes.
2. La règle `payment_error_spike` détecte plus de 20 erreurs sur 5 minutes.
3. Le cooldown est respecté.
4. Une notification email et un webhook sont envoyés.
5. L'alerte apparaît dans le tableau de bord avec la gravité `critical`.
