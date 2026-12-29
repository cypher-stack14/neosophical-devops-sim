# Mini DevOps Simulation

A minimal FastAPI demo for Option 4 of the Mini DevOps Simulation assignment. No starter repository or AWS sandbox was provided, so this repository creates a small dummy API and adds the requested container, CI/CD, monitoring, load-test, automation, and infrastructure-plan artifacts.

## Application

- `GET /` — welcome JSON
- `GET /health` — status, uptime, and `APP_ENV` (defaults to `local`)
- `GET /items/{item_id}` — dummy item; IDs `<= 0` return HTTP 400

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://localhost:8000/docs` for Swagger UI.

## Docker

```bash
docker compose up --build -d
docker compose ps
curl --fail http://localhost:8000/health
docker compose logs --tail 100 neosophical-app
docker compose down
```

The compose service builds the multi-stage image, runs as `appuser`, exposes port 8000, applies CPU/memory limits and log rotation, and uses a health check. `.env` is optional; set `APP_ENV=...` there when needed.

## CI/CD

`.github/workflows/ci-cd.yml` runs on pushes and pull requests to `main`. `test-and-lint` uses Python 3.12, installs requirements plus flake8, runs a syntax-focused flake8 check, and runs pytest. A push to `main` then runs `build-and-deploy`, builds and pushes `ghcr.io/${{ github.repository }}:latest` and a SHA-tagged image.

The SSH deploy step is gated by `SANDBOX_HOST`. Configure `SANDBOX_HOST`, `SANDBOX_USER`, `SANDBOX_SSH_KEY`, and optional `SANDBOX_PORT`; the target host must have Docker Compose and a `~/neosophical-devops-sim` checkout containing this compose file. If the host secret is absent, CI skips deployment.

## Monitoring and load testing

Run the health automation:

```bash
./scripts/health_check.sh
HEALTH_URL=http://localhost:8000/health ./scripts/health_check.sh
```

Run k6 after the app is up:

```bash
k6 run loadtest/smoke.js
```

The smoke test ramps to 10 VUs over 15 seconds, sustains 25 VUs for 30 seconds, ramps down over 15 seconds, and checks p95 `<500 ms` plus error rate `<1%`.

| Run | p50 latency | p95 latency | p99 latency | Throughput (RPS) | Error rate |
|---|---|---|---|---|---|
| `<date/environment>` | `<ms>` | `<ms>` | `<ms>` | `<RPS>` | `<%>` |

Use `docker stats --no-stream` and `docker compose logs --tail 100` alongside k6 for CPU, memory, and application evidence.

## RCA template: self-seeded faults

| Fault | Symptom | Investigation commands | Root cause | Fix | Verification | Rollback |
|---|---|---|---|---|---|---|
| 1. Port mismatch in docker-compose | Host curl fails or connects to wrong service; compose reports app on a different host port | `docker compose ps`; `docker compose config`; `docker port neosophical-app`; `curl -v http://localhost:<expected>/health` | Compose host mapping differs from expected `8000:8000`, for example `8001:8000` or `8000:8001` | Restore `8000:8000` in `docker-compose.yml`, then `docker compose up -d --force-recreate` | `curl --fail http://localhost:8000/health`; `docker compose ps` | Reapply the previous compose mapping and recreate the container |
| 2. Broken HEALTHCHECK path `/healthz` | Container becomes unhealthy while API still responds on `/health`; `docker inspect` shows failed health probes | `docker inspect neosophical-app --format '{{json .State.Health}}'`; `docker compose logs`; `curl -v http://localhost:8000/health`; `curl -v http://localhost:8000/healthz` | HEALTHCHECK or compose health test points to nonexistent `/healthz` | Change health probe to `http://localhost:8000/health` or the compose Python probe URL, rebuild/recreate | `docker inspect ... --format '{{.State.Health.Status}}'` returns `healthy`; health endpoint returns 200 | Restore previous image/compose health test if the rollback image was known-good |

## Infrastructure plan: 5 applications on 2 servers

```mermaid
flowchart LR
  DNS[DNS + TLS] --> Nginx[Nginx reverse proxy]
  Nginx --> A1[App 1]
  Nginx --> A2[App 2]
  Nginx --> A3[App 3]

  subgraph Server1[Server 1]
    Nginx
    A1
    A2
    A3
  end

  subgraph Server2[Server 2]
    A4[App 4 compute/worker]
    A5[App 5 compute/worker]
    PG[(PostgreSQL)]
    Redis[(Redis)]
  end

  A4 --> PG
  A5 --> PG
  A4 --> Redis
  A5 --> Redis
  PG -->|daily backup| S3[(S3 object storage)]
  Redis -->|daily snapshot| S3
```

Server 1 hosts Nginx and three web applications. Server 2 hosts two compute/worker applications plus PostgreSQL and Redis. Use DNS records for all public hostnames, Let's Encrypt/ACME or managed certificates for TLS, and Nginx upstreams with proxy headers and timeouts.

- **Scaling:** Add a load balancer and replicated application nodes; move PostgreSQL/Redis to managed services or dedicated replicas; use queues and workers for asynchronous growth.
- **Access:** SSH allowlists/VPN/bastion, key-only SSH, least-privilege service accounts, firewall ports 80/443 plus admin VPN, and disabled root/password login.
- **Secrets:** Use a secret manager or encrypted host-level secret files with strict permissions; never commit secrets; rotate credentials and deploy via runtime injection.
- **Backups:** Daily PostgreSQL logical/physical backups and Redis snapshots to S3 with versioning and lifecycle retention. Encrypt in transit/at rest and test restores.
- **RPO/RTO:** Initial target RPO 24 hours and RTO 4 hours for this demo; tighten after business-impact analysis. PostgreSQL WAL archiving and Redis persistence can reduce RPO.
- **Recovery:** Restore the latest S3 backup to a clean server, validate integrity, start PostgreSQL/Redis, deploy pinned application images, update DNS/SSL, run smoke tests, and monitor before traffic is restored.

## Limitations and next steps

This demo has no real AWS sandbox, persistent database, distributed tracing, or production alerting. Next steps: add managed TLS/DNS, centralized logs and metrics, alert rules, database migrations, immutable image promotion, vulnerability scanning, SBOMs, signed images, automated restore tests, and a real staged deployment with rollback.
