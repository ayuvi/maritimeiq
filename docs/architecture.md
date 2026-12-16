# MaritimeIQ Technical Architecture

## Data Sources

- Shipping REST API.
- Terminal CSV files.
- Logistics Excel files.

## Medallion Architecture

Bronze preserves source records with ingestion metadata.

Silver standardizes, validates, and identifies invalid records.

Gold publishes business-oriented analytical data marts.

| Gold Data Mart | Purpose |
|---|---|
| perjalanan_kontainer | Container visibility |
| risiko_demurrage | Financial risk monitoring |
| ketepatan_voyage | Voyage punctuality |
| kinerja_terminal_harian | Terminal performance |
| pengiriman_darat_harian | Inland logistics performance |

## Data Reliability

The pipeline creates an isolated candidate database.

Only validated candidates may replace the trusted serving database.

Failed candidates preserve the previous Last-Known-Good database.

## AI Architecture

The OpenAI Agent accesses validated analytical data through controlled
tools and a read-only SQL guard.

AI recommendations support management decisions.

## Application Architecture

- FastAPI provides backend services.
- Streamlit provides executive dashboards.
- n8n orchestrates workflows.
- Telegram delivers operational notifications.
- SMTP delivers executive reports.
- DuckDB stores validated analytical data.

## Deployment

Docker services communicate through a shared network.

The internal backend address is http://api:8002.

Development and Docker serving databases are isolated.

## Governance

New data source onboarding generates a draft data contract.

Human approval is required before ingestion.

Interactive Telegram AI chat is not currently implemented.
