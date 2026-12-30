# Slides de soutenance — 20 minutes

15 slides, environ 1 minute chacune, plus 5 minutes de démonstration et de questions. Le texte entre guillemets est ce que tu peux dire à l'oral.

| # | Titre | Ce que tu dis | À montrer à l'écran |
|---|---|---|---|
| 1 | Introduction | « Bonjour, je présente ELK E-Commerce Monitoring, une plateforme de centralisation et d'analyse des logs e-commerce. » | Page d'accueil |
| 2 | Problème | « Sans centralisation, les erreurs de paiement et la fraude sont visibles trop tard dans chaque service. » | Wireframe accueil |
| 3 | Objectifs | « Centraliser, rechercher, visualiser, alerter et suivre les logs en temps réel. » | Liste F01–F20 |
| 4 | Scénario A | « J'ai retenu le scénario e-commerce car il donne des KPI métier concrets et un cas d'alerte réaliste. » | `docs/00-scenario-A-et-repo.md` |
| 5 | Acteurs | « Quatre acteurs : administrateur, analyste, métier et système d'alerting. » | Diagramme des cas d'utilisation |
| 6 | Analyse | « L'analyse fonctionnelle contient 20 exigences ; l'analyse non fonctionnelle couvre performance, sécurité et observabilité. » | `docs/01-analyse-fonctionnelle.md` |
| 7 | Architecture C4 | « Vue contexte, conteneurs et composants : la webapp parle à Elasticsearch, MongoDB et Redis. » | `docs/03-architecture-c4.md` |
| 8 | Déploiement | « Sept conteneurs, un réseau bridge et cinq volumes nommés. Un seul `docker compose up`. » | `docker-compose.yml` |
| 9 | Données | « Un template `logs-*` pour Elasticsearch, des collections MongoDB et des clés Redis. » | `docs/04-sequences-et-modeles-donnees.md` |
| 10 | Backend | « L'upload valide et masque les cartes, deux pipelines Logstash séparent CSV et JSON, la recherche passe par le cache Redis. » | `/api/v1/upload`, `/api/v1/logs` |
| 11 | Frontend | « Cinq pages réelles en Bootstrap 5 et Chart.js, plus l'iframe Kibana. » | Page recherche et détail |
| 12 | Kibana | « Trois visualisations exportées : volume, erreurs par service, score de fraude. » | Dashboard Kibana |
| 13 | Modules avancés | « Module G : règles, worker et notifications. Module H : WebSocket et compteur de logs. » | `/alerts` et `/live` |
| 14 | Sécurité | « Mot de passe haché, session Redis d'une heure, rôles, masquage PCI et secrets hors Git. » | `/login`, `.env.example` |
| 15 | Bilan | « Six sprints, 34 tickets Done, 158 points, un PDF cumulatif de plus de 40 pages avec le guide de réponses. » | PDF cumulatif |

## Démonstration (5 minutes)

1. `docker compose up --build` — montrer les conteneurs healthy.
2. Ouvrir `http://localhost:8000` — montrer les 4 KPI et les graphiques.
3. Aller sur Upload — déposer `data/logs_transactions.csv` — montrer la progression et l'aperçu.
4. Aller sur Recherche — filtrer `ERROR` + `payment-api` — montrer le détail et l'export CSV.
5. Ouvrir Kibana — montrer le dashboard importé.
6. Aller sur Live et Alertes — montrer le flux et une règle active.

## Répétition

- Lire chaque slide à voix haute une fois (environ 12 minutes).
- Répéter la démo deux fois sans notes.
- Réviser les 20 questions de `docs/30-guide-questions-professeur.md`.
- Prévoir une réponse de 30 secondes maximum par question.
- Vérifier que le PDF est ouvert sur la slide 15 avant les questions.
