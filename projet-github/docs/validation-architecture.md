# Validation de l'architecture — Jalon S1

## Objet

Dossier de validation de l'architecture remis à l'encadrant à la fin de la semaine 1, conformément au planning du cahier des charges.

## Pièces du dossier

| Livrable | Fichier | État |
|---|---|---|
| Analyse fonctionnelle et non fonctionnelle (5-8 p.) | `01-analyse-fonctionnelle.md` | Produit |
| Acteurs, user stories, règles métier, cas d'utilisation | `02-acteurs-user-stories-regles-cas.md` | Produit |
| Architecture C4 et déploiement Docker | `03-architecture-c4.md` | Produit |
| Diagrammes de séquence et modèles de données | `04-sequences-et-modeles-donnees.md` | Produit |
| 5 wireframes | `05-wireframes.md` + `wireframes/` | Produit |
| Scénario retenu et dépôt local | `00-scenario-A-et-repo.md` | Produit |

## Grille de validation

| Critère | Attendu | Constat |
|---|---|---|
| Scénario justifié | Scénario A avec KPI et cas d'alerte | OK |
| Périmètre clair | Types de logs et hors périmètre | OK |
| Acteurs identifiés | Admin, analyste, métier, système d'alerting | OK |
| Chaîne complète | Upload → Logstash → Elasticsearch → recherche → Kibana | OK |
| Services et réseau | 9 conteneurs, réseau bridge, ports documentés | OK |
| Persistance | Volumes ES, MongoDB, Redis, watched | OK |
| Résilience | Healthchecks et `restart: unless-stopped` | OK |
| Sécurité | `.env.example` sans secret, masquage PCI, RGPD | OK |
| Modèles de données | Mapping ES, collections MongoDB, clés Redis | OK |
| Maquettes | 5 pages couvrant les parcours principaux | OK |
| Faisabilité S2 | Stack compatible avec Docker Compose et `python:3.11-slim` | OK |

## Décisions à confirmer par l'encadrant

1. **Index unique `logs-*`** avec template plutôt qu'un index par type de log.
2. **Deux pipelines Logstash** (CSV et JSON) plutôt qu'un pipeline unique avec conditionnels.
3. **Worker d'alerting séparé** de la webapp.
4. **Kibana intégré par iframe** dans l'application web.

## Conclusion

Le dossier est complet et prêt pour relecture. La signature de l'encadrant reste une étape externe : elle ne peut pas être produite dans le dépôt.

```
Nom de l'encadrant : ..............................................
Date : ...........................................................
Décision : [ ] Validé   [ ] Validé avec réserves   [ ] À reprendre
Réserves éventuelles : ............................................
Signature : .......................................................
```

## Statut du jalon

- [x] Livrables S1 produits
- [ ] Validation signée par l'encadrant (action externe)
