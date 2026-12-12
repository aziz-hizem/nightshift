# nightshift

**English** · [Français](README.fr.md)

**Monitor a nightly billing job, and warn the team when it hasn't run.**

Every night, a job produces the customers' invoices. If it crashes or never finishes, the invoices don't go out: customers are billed late and the money comes in late. The operations team has to know **before** the business notices. This project builds that monitoring: a dashboard, and an alert that fires when no run has succeeded recently.

> Personal learning project. **The billing job and all its data are simulated**: there is no link to any real system. The point of the project is how the job is monitored.

![Dashboard during normal operation](docs/dashboard-ok.png)

## How it works

![nightshift architecture](docs/architecture.png)

1. The **billing job** simulates a run (customers, invoices, rejects, duration), then pushes its numbers to the **Pushgateway**. In the demo, a "night" lasts one minute.
2. **Prometheus** scrapes the Pushgateway every 15 seconds, keeps the history and evaluates the alert rule.
3. **Grafana** shows the "Nightly billing" dashboard, built on Prometheus.
4. **Ansible** starts the whole stack and checks that every service responds.

### Metrics sent by the job

| Metric | Meaning |
|---|---|
| `billing_last_run_invoices` | invoices produced by the last successful run |
| `billing_last_run_errors` | customers rejected in the last successful run |
| `billing_last_run_duration_seconds` | duration of the last successful run |
| `billing_last_success_timestamp_seconds` | time of the last successful run |
| `billing_last_failure_timestamp_seconds` | time of the last failed run |

### The alert

`BillingRunStale` fires when the last successful run is **more than 3 minutes** old, and that has been true **for at least 1 minute**:

```yaml
expr: time() - billing_last_success_timestamp_seconds > 180
for: 1m
```

It covers both possible failures: the job is **stopped**, or it **runs but fails**. Tested in both cases, it goes to FIRING about 4 minutes after the last successful run (3 minutes of threshold + 1 minute of confirmation).

![Dashboard during an outage](docs/dashboard-firing.png)

![The alert firing in Prometheus](docs/alert-firing.png)

![The same alert in Grafana](docs/grafana-alert-firing.png)

## Running the project

Requirements: Docker Engine with the Docker Compose v2 plugin. For Ansible: Python 3.13 or newer.

**With Docker Compose:**

```bash
git clone https://github.com/aziz-hizem/nightshift.git
cd nightshift
docker compose up -d
```

**With Ansible** (starts the stack, then waits until Prometheus, the Pushgateway and Grafana respond):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ansible-galaxy collection install -r ansible/requirements.yml
ansible-playbook ansible/deploy.yml
```

Running the playbook again on a stack that is already in order changes nothing (`changed=0`). If a container was stopped or removed, it is put back.

**Access** (only from the machine itself):

| Service | Address |
|---|---|
| Grafana | http://localhost:3000 (`admin` / `admin` on first login, then a forced password change) |
| Prometheus, alerts page | http://localhost:9090/alerts |
| Pushgateway | http://localhost:9091 |

**Cause an outage to see the alert:**

```bash
docker compose stop billing-job      # outage 1: the job is stopped
docker compose start billing-job     # back to normal
```

For outage 2 (the job runs but every run fails), set `FAILURE_RATE: "1"` in `compose.yaml`, run `docker compose up -d`, then set it back to `"0"`.

## Repository layout

```
nightshift/
├── compose.yaml                     # the 4 services
├── batch/                           # the simulated billing job (Python) and its Dockerfile
├── prometheus/
│   ├── prometheus.yml               # what to scrape, and how often
│   └── rules/billing.yml            # the alert rule
├── grafana/
│   ├── provisioning/                # data source and dashboard loading
│   └── dashboards/nightly-billing.json
├── ansible/                         # inventory, required collection, playbook
├── ansible.cfg
└── requirements-dev.txt             # development tools (ansible-core, ruff)
```

## Why these choices

- **The job pushes its numbers**: it stops before Prometheus would come to scrape it.
- **The alert looks at the time of the last success**, not at the numbers: the Pushgateway keeps the last value forever, even if the job is dead.
- **A failure never erases the last success** (`pushadd` instead of `push`).
- **Everything is in git**: Grafana, the rules and the deployment are recreated identically on any machine.

## What I learned

- **Prometheus**: instrument a Python job, write PromQL queries, create and test an alert rule (`promtool`).
- **Grafana**: build a dashboard, then ship it as code with its data source.
- **Ansible**: write an inventory and a playbook that deploys and checks the stack, idempotent (`changed=0`).
- **Docker Compose**: run 4 services together (network, volumes, built images).
- **Debugging**: read the logs, and cause outages on purpose to check that the alert catches them.

## Next steps

- Send the alerts by email or Telegram (Alertmanager).
- Also alert on a rejection rate that is too high.
- Test the alert rules in a GitHub Actions CI.
- Deploy with Ansible to a real remote machine.

## Technologies

Python · Prometheus · Pushgateway · PromQL · Grafana · Docker Compose · Ansible
