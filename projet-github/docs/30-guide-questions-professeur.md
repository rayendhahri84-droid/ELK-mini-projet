# Guide — Répondre aux questions du professeur

Ce chapitre est fait pour t'aider à répondre à l'oral. Chaque question est suivie d'une réponse courte, avec le mot-clé important en premier.

## 1. Qu'est-ce que la stack ELK et pourquoi l'avoir choisie ?

**Réponse :** ELK = Elasticsearch, Logstash, Kibana. **Elasticsearch** stocke et recherche les logs très vite, **Logstash** les collecte et les transforme, **Kibana** les visualise. Je l'ai choisie parce que le cahier des charges l'impose et parce qu'elle couvre toute la chaîne : collecte → indexation → recherche → graphiques.

## 2. Pourquoi le scénario A (e-commerce) ?

**Réponse :** Parce qu'il produit des logs variés (commandes, paiements, erreurs, navigation, fraude) et des KPI métier clairs : taux de conversion, abandon de panier, erreurs de paiement. Le cas d'alerting est concret : un pic d'erreurs de paiement.

## 3. Pourquoi Docker et Docker Compose ?

**Réponse :** Pour avoir un environnement identique partout et un seul lanceur : `docker compose up`. Chaque service est indépendant, on peut le redémarrer seul, et les volumes gardent les données même si on supprime les conteneurs.

## 4. Quel est le rôle de chaque service ?

| Service | Rôle en une phrase |
|---|---|
| webapp (Flask) | Interface web, upload, validation et API REST |
| Logstash | Lit les fichiers, transforme les logs et les envoie à Elasticsearch |
| Elasticsearch | Indexe et recherche les logs |
| Kibana | Affiche les graphiques et les tableaux de bord |
| MongoDB | Stocke les métadonnées des fichiers et l'historique des recherches |
| Redis | Cache les requêtes, garde les sessions et gère le cooldown des alertes |
| worker d'alerting | Vérifie les règles et envoie les notifications (Sprint 5) |
| nginx | Reverse proxy optionnel |

## 5. Comment un fichier CSV arrive-t-il jusqu'à Kibana ?

**Réponse :** En 6 étapes :
1. l'utilisateur dépose le fichier dans la webapp (`POST /api/v1/upload`) ;
2. la webapp vérifie l'extension, la taille et affiche les 10 premières lignes ;
3. elle copie le fichier dans le dossier partagé `watched` ;
4. Logstash détecte le fichier, parse les colonnes, convertit les nombres et envoie les documents ;
5. Elasticsearch les indexe dans `logs-AAAA.MM.JJ` ;
6. Kibana lit l'index pattern `logs-*` et affiche les résultats.

## 6. Pourquoi avoir deux pipelines Logstash ?

**Réponse :** Parce que les formats sont différents. Le pipeline **CSV** gère les colonnes séparées par des virgules avec en-tête. Le pipeline **JSON** lit directement des objets. Séparer les deux permet d'avoir une gestion d'erreurs adaptée à chaque format.

## 7. Pourquoi MongoDB ET Redis en plus d'Elasticsearch ?

**Réponse :** Ce ne sont pas les mêmes rôles. Elasticsearch sert à **rechercher les logs**. MongoDB stocke les **données d'application** : fichiers uploadés, historique des recherches, règles d'alerte. Redis sert au **cache** et aux **données temporaires** : sessions, limitation de débit, cooldown des alertes.

## 8. Comment fonctionne la recherche et pourquoi est-elle rapide ?

**Réponse :** La webapp construit une requête Elasticsearch avec le texte libre et les filtres (niveau, service, dates). Avant d'interroger Elasticsearch, elle regarde dans Redis avec une clé calculée à partir des paramètres. Si le résultat est en cache, on le renvoie directement (TTL de 5 minutes). La pagination est de 50 résultats, triés par date décroissante.

## 9. Comment l'upload est-il sécurisé ?

**Réponse :** Trois contrôles : extension autorisée (`.csv`, `.json`, `.txt`), taille maximale 100 Mo, et masquage des numéros de carte bancaire par une regex avant l'écriture du fichier. Les secrets sont dans `.env`, jamais dans Git.

## 10. Où sont stockées les données ?

**Réponse :** Dans cinq volumes Docker nommés : `esdata` pour Elasticsearch, `mongodata` pour MongoDB, `redisdata` pour Redis, `watched` pour les fichiers déposés et `data` pour les données générées et les erreurs de parsing.

## 11. Quels indicateurs métier sont suivis ?

**Réponse :** Le taux de conversion, le taux d'abandon de panier, le temps moyen de traitement des commandes, le nombre d'erreurs par service et la détection des pics de trafic. Ils sont affichés sur la page d'accueil et dans Kibana.

## 12. Comment fonctionne le module G (alerting) ?

**Réponse :** Le worker lit les règles dans MongoDB, interroge Elasticsearch toutes les 30 secondes, compare le nombre d'erreurs au seuil, respecte un cooldown dans Redis, puis envoie un email et un webhook. L'alerte est ensuite visible dans le tableau de bord.

## 13. Comment fonctionne le module H (temps réel) ?

**Réponse :** Une connexion WebSocket pousse les nouveaux logs toutes les 2 secondes vers la page Live Logs. L'utilisateur peut mettre en pause et filtrer par niveau, avec des alertes visuelles quand le seuil est dépassé.

## 14. Quels sont les critères de recette ?

**Réponse :** `docker compose up` sans erreur, upload d'un CSV visible dans Elasticsearch en moins de 10 secondes, recherche filtrée correcte, métadonnées dans MongoDB, dashboard Kibana exporté, pages responsive sans erreur JavaScript, au moins deux modules avancés et démarrage sur machine vierge avec le README.

## 15. Quel est l'état d'avancement ?

**Réponse :** Les 6 sprints sont terminés : analyse, infrastructure, backend, frontend/Kibana, modules avancés (alerting + temps réel), puis tests, documentation et soutenance. Les 34 tickets sont Done dans Jira et le PDF cumulatif contient toutes les explications.

## 16. Quelle est la différence entre un Epic et un Sprint dans Jira ?

**Réponse :** L'Epic représente un lot fonctionnel (un sprint complet), le Sprint est la période de travail pendant laquelle on réalise les tickets. Chaque story est rattachée à un Epic et placée dans un Sprint, avec des story points et une priorité.

## 17. Que faire si Elasticsearch consomme trop de mémoire ?

**Réponse :** Je limite le heap Java dans le docker-compose avec `ES_JAVA_OPTS=-Xms512m -Xmx512m` et je prévois au moins 4 Go de RAM pour Docker.

## 18. Comment relancer le projet sur une machine vierge ?

**Réponse :** `copy .env.example .env`, puis `python scripts/generate_logs.py -n 200`, puis `docker compose up --build`. Ensuite j'ouvre `http://localhost:8000` et `http://localhost:5601`.

## 19. Quelle a été la difficulté principale ?

**Réponse :** Coordonner les dépendances entre services : Elasticsearch doit être healthy avant Kibana et Logstash, MongoDB et Redis avant la webapp. J'ai résolu ça avec les `depends_on` conditionnés par les healthchecks.

## 20. Pourquoi ce PDF ?

**Réponse :** Parce qu'il regroupe tous les livrables et le raisonnement derrière chaque choix. Quand le professeur demande pourquoi j'ai fait quelque chose, je peux ouvrir le chapitre correspondant et montrer l'explication.
