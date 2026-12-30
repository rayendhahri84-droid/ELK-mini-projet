# 00 — Scénario retenu et dépôt Git

## Décision

Le **scénario A (plateforme e-commerce)** est retenu.

## Justification

| Critère | Scénario A |
|---|---|
| Volume de logs | Plusieurs milliers de commandes/jour, donc volume réaliste pour Elasticsearch |
| Variété des logs | Transactions, erreurs applicatives, navigation, performance, fraude |
| Indicateurs métier | Taux de conversion, abandon de panier, temps de traitement, erreurs par service |
| Cas d'alerting | Pic d'erreurs de paiement : règle simple et démontrable |
| Faisabilité | Données simulées par Faker, aucun paiement réel |

Les scénarios B (monitoring infrastructure simple) et C (logs applicatifs génériques) sont écartés : ils produisent moins de variété et manquent de KPI métier parlants pour le responsable métier.

## Périmètre

**Inclus** : transactions, erreurs, comportement utilisateur, performance, fraude.

**Hors périmètre** : connexion à une vraie plateforme de vente, facturation réelle, déploiement en production. Les logs sont générés par un script Python avec Faker.

## Dépôt Git

- Dépôt local créé : `ChaProjects/ELK-Mini-Projet`
- Branche principale : `main`
- Fichiers versionnés : `README.md`, `.gitignore`, `.env.example`, `docs/`, `wireframes/`
- Secrets exclus : `.env` est ignoré ; seul `.env.example` est versionné

### Publication à faire par l'auteur

```bash
cd ChaProjects/ELK-Mini-Projet
git remote add origin https://github.com/<compte>/elk-ecommerce-monitoring.git
git branch -M main
git push -u origin main
```

> Le remote GitHub n'est pas encore configuré : aucun identifiant GitHub n'était disponible lors de la production de ce livrable.

## Statut

- [x] Scénario choisi et justifié
- [x] Structure du dépôt local créée
- [ ] Remote GitHub configuré et premier push effectué (action utilisateur)
