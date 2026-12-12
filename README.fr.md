# nightshift

[English](README.md) · **Français**

**Surveiller un traitement de facturation de nuit, et prévenir l'équipe s'il n'a pas tourné.**

Chaque nuit, un traitement produit les factures des clients. S'il plante ou ne se termine pas, les factures ne sortent pas : les clients sont facturés en retard et l'argent arrive en retard. L'équipe d'exploitation doit le savoir **avant** que le métier ne s'en rende compte. Ce projet construit cette surveillance : un tableau de bord, et une alerte qui se déclenche quand aucun run n'a réussi récemment.

> Projet d'apprentissage personnel. **Le traitement de facturation et toutes ses données sont simulés** : aucun lien avec un système réel. L'intérêt du projet est la façon dont le traitement est observé.

![Tableau de bord en fonctionnement normal](docs/dashboard-ok.png)

## Comment ça marche

![Architecture de nightshift](docs/architecture.png)

1. Le **job de facturation** simule un run (nombre de clients, factures, rejets, durée), puis dépose ses chiffres au **Pushgateway**. En démonstration, la « nuit » dure une minute.
2. **Prometheus** relève le Pushgateway toutes les 15 secondes, garde l'historique et évalue la règle d'alerte.
3. **Grafana** affiche le tableau de bord « Nightly billing » à partir de Prometheus.
4. **Ansible** démarre toute la pile et vérifie que chaque service répond.

### Les métriques envoyées par le job

| Métrique | Sens |
|---|---|
| `billing_last_run_invoices` | factures produites au dernier run réussi |
| `billing_last_run_errors` | clients rejetés au dernier run réussi |
| `billing_last_run_duration_seconds` | durée du dernier run réussi |
| `billing_last_success_timestamp_seconds` | heure du dernier run réussi |
| `billing_last_failure_timestamp_seconds` | heure du dernier run échoué |

### L'alerte

`BillingRunStale` se déclenche quand le dernier run réussi date de **plus de 3 minutes**, et que la situation dure **depuis au moins 1 minute** :

```yaml
expr: time() - billing_last_success_timestamp_seconds > 180
for: 1m
```

Elle couvre les deux pannes possibles : le job est **arrêté**, ou il **tourne mais échoue**. Testée dans les deux cas, elle passe en FIRING environ 4 minutes après le dernier run réussi (3 minutes de seuil + 1 minute de confirmation).

![Tableau de bord pendant une panne](docs/dashboard-firing.png)

![L'alerte déclenchée dans Prometheus](docs/alert-firing.png)

![La même alerte vue dans Grafana](docs/grafana-alert-firing.png)

## Lancer le projet

Prérequis : Docker Engine avec le plugin Docker Compose v2. Pour Ansible : Python 3.13 ou plus récent.

**Avec Docker Compose :**

```bash
git clone https://github.com/aziz-hizem/nightshift.git
cd nightshift
docker compose up -d
```

**Avec Ansible** (démarre la pile puis attend que Prometheus, le Pushgateway et Grafana répondent) :

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ansible-galaxy collection install -r ansible/requirements.yml
ansible-playbook ansible/deploy.yml
```

Relancer le playbook sur une pile déjà en ordre ne change rien (`changed=0`). Si un conteneur a été arrêté ou supprimé, il est remis en place.

**Accès** (uniquement depuis la machine elle-même) :

| Service | Adresse |
|---|---|
| Grafana | http://localhost:3000 (`admin` / `admin` à la première connexion, puis changement imposé) |
| Prometheus, page des alertes | http://localhost:9090/alerts |
| Pushgateway | http://localhost:9091 |

**Provoquer une panne pour voir l'alerte :**

```bash
docker compose stop billing-job      # panne 1 : le job est arrêté
docker compose start billing-job     # retour à la normale
```

Pour la panne 2 (le job tourne mais chaque run échoue), passer `FAILURE_RATE: "1"` dans `compose.yaml`, lancer `docker compose up -d`, puis remettre `"0"`.

## Organisation du dépôt

```
nightshift/
├── compose.yaml                     # les 4 services
├── batch/                           # le job de facturation simulé (Python) et son Dockerfile
├── prometheus/
│   ├── prometheus.yml               # quoi relever, toutes les combien
│   └── rules/billing.yml            # la règle d'alerte
├── grafana/
│   ├── provisioning/                # source de données et chargement des tableaux de bord
│   └── dashboards/nightly-billing.json
├── ansible/                         # inventaire, collection requise, playbook
├── ansible.cfg
└── requirements-dev.txt             # outils de développement (ansible-core, ruff)
```

## Pourquoi ces choix

- **Le job pousse ses chiffres** : il s'arrête avant que Prometheus ne passe les relever.
- **L'alerte regarde l'heure du dernier succès**, pas les chiffres : le Pushgateway garde la dernière valeur pour toujours, même si le job est mort.
- **Un échec n'efface jamais le dernier succès** (`pushadd` au lieu de `push`).
- **Tout est dans git** : Grafana, les règles et le déploiement se recréent à l'identique sur n'importe quelle machine.

## Ce que j'ai appris

- **Prometheus** : instrumenter un job Python, écrire des requêtes PromQL, créer et tester une règle d'alerte (`promtool`).
- **Grafana** : construire un tableau de bord, puis le livrer comme code avec sa source de données.
- **Ansible** : écrire un inventaire et un playbook qui déploie et vérifie la pile, idempotent (`changed=0`).
- **Docker Compose** : faire tourner 4 services ensemble (réseau, volumes, images construites).
- **Déboguer** : lire les logs, et provoquer des pannes exprès pour vérifier que l'alerte les détecte.

## Prochaines étapes

- Envoyer les alertes par e-mail ou Telegram (Alertmanager).
- Alerter aussi sur un taux de rejets trop élevé.
- Tester les règles d'alerte dans une CI GitHub Actions.
- Déployer avec Ansible sur une vraie machine distante.

## Technologies

Python · Prometheus · Pushgateway · PromQL · Grafana · Docker Compose · Ansible
