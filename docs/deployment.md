# MaritimeIQ Deployment Guide

## Requirements

- Python 3.12
- Docker and Docker Compose
- OpenAI API credentials
- Telegram credentials for alerts
- SMTP or Mailpit for email testing

## Python Environment

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-lock.txt

## Environment Configuration

Create .env from .env.example when it does not already exist.

Configure an authorized OpenAI API key and model.

Never commit credentials.

## Generate Synthetic Data

For a fresh installation:

    python scripts/gen_data.py data/source/normal --skenario normal --seed 14
    python scripts/gen_data.py data/source/telat --skenario telat --seed 14
    python scripts/gen_data.py data/source/rusak --skenario rusak --seed 14

Do not overwrite existing fixtures unintentionally.

## Docker Deployment

These commands use standard Docker.
For Colima, use docker --context colima instead of docker.

Prepare the external network if it does not exist:

    docker network inspect maritimeiq-docker_default >/dev/null 2>&1 || docker network create maritimeiq-docker_default

Build the application image:

    docker compose -p maritimeiq-docker -f compose.app.yaml -f compose.app.network.yaml build mock-shipping

Start the backend:

    docker compose -p maritimeiq-docker -f compose.app.yaml -f compose.app.network.yaml up -d mock-shipping api

Initialize publication:

    curl -fsS --max-time 180 -X POST http://localhost:8003/pipeline/run -H 'Content-Type: application/json' -d '{"scenario":"normal"}'

The first health check may return HTTP 503 before publication.

Verify the trusted serving database:

    curl -fsS http://localhost:8003/health
    curl -fsS http://localhost:8003/status

Start the dashboard:

    docker compose -p maritimeiq-docker -f compose.app.yaml -f compose.app.network.yaml up -d dashboard

## n8n Setup

Configure .env.n8n using the required Compose environment settings.

Start n8n:

    docker compose --env-file .env.n8n -p maritimeiq -f compose.n8n.yaml -f compose.n8n.network.yaml up -d

Import the five sanitized workflow JSON files.

Configure credentials, Telegram chat IDs, webhook authentication,
and SMTP or Mailpit before publishing workflows.

See n8n_credential_setup.md.

## Local Access

| Service | Address |
|---|---|
| API | http://localhost:8003 |
| Dashboard | http://localhost:8503 |
| n8n | http://localhost:5691 |
| Mailpit if configured | http://localhost:8025 |

## Failure Testing

Configure mock shipping to the matching normal, telat, or rusak
scenario before executing the corresponding pipeline.

Verify source metadata consistency.

Never bypass the publication quality gate.

## Known Limitations

- Local Docker functional testing passed.
- Final network configuration validation passed.
- Fresh installation requires local credential and SMTP service setup.
- Final container recreation remains untested.
- Public VPS deployment is pending.
- VPS security and backup integrity must be verified before deployment.
