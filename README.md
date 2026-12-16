# MaritimeIQ

AI-Powered Maritime Data Integration and Executive Intelligence Platform.

Hacktiv8 Applied AI Engineer Capstone Project 2026.

## Overview

MaritimeIQ integrates synthetic shipping, terminal, and logistics data
into trusted analytical datasets for executive decision-making.

The platform combines data engineering, data quality governance,
AI-powered analytics, workflow automation, and executive dashboards.

## Business Objectives

- Integrate heterogeneous maritime data sources.
- Monitor container movements and operational risks.
- Estimate demurrage and detention exposure.
- Support executive decision-making through AI.
- Automate operational alerts and executive reporting.
- Preserve trusted data when incoming data fails validation.

## System Architecture

```mermaid
flowchart TD
    A[Shipping API] --> D[Bronze Ingestion]
    B[Terminal CSV] --> D
    C[Logistics Excel] --> D
    E[Data Contracts] --> D
    D --> F[Silver Transformation]
    F --> G{Quality Gate}
    G -->|Pass| H[Gold Data Marts]
    G -->|Fail| I[Reject Publication]
    I --> J[Last-Known-Good]
    H --> K[Trusted Serving Database]
    J --> K
    K --> L[FastAPI]
    L --> M[Streamlit Dashboard]
    L --> N[AI Agent and SQL Guard]
    L --> O[n8n Automation]
    O --> P[Telegram Alerts]
    O --> Q[Executive Email]
```

## Key Features

- Contract-driven REST API, CSV, and Excel ingestion.
- Bronze, Silver, and Gold Medallion Architecture.
- 19 dbt models and 34 data quality tests.
- Quality-gated publication and Last-Known-Good protection.
- AI-powered analytics with read-only SQL security.
- Executive dashboard and operational risk monitoring.
- Five automated n8n workflows.
- Docker Compose deployment.

## Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python 3.12 |
| Data Processing | Pandas |
| Database | DuckDB |
| Transformation | dbt |
| Backend | FastAPI |
| Applied AI | OpenAI Agents SDK |
| SQL Security | SQLGlot |
| Dashboard | Streamlit and Plotly |
| Automation | n8n |
| Notifications | Telegram and SMTP |
| Deployment | Docker Compose |

## Workflow Automation

| Workflow | Purpose |
|---|---|
| WF1 | Daily Data Pipeline |
| WF2 | Operational Risk Alerts |
| WF3 | Executive AI Gateway |
| WF4 | Weekly Executive Briefing |
| WF5 | Data Source Onboarding |

## Validated Business Metrics

Reference snapshot: 14 December 2026, 07:03 WIB.

| Metric | Value |
|---|---:|
| Unique Containers | 255 |
| Container Volume | 396 TEU |
| Operational Alerts | 67 |
| Overdue Risk Records | 27 |
| Near Free Time Expiry | 40 |
| Estimated Demurrage | IDR 4,500,000 |
| Estimated Detention | IDR 43,350,000 |
| Total Estimated D&D | IDR 47,850,000 |
| Voyage Punctuality | 45.45% |
| Delayed Voyages | 6 of 11 |

All metrics are based on synthetic data.

## Validation Results

| Test | Result |
|---|---|
| dbt Quality Tests | 34/34 passed |
| SQL Guard | 18/18 passed |
| AI Evaluation | 10/10 passed |
| Delayed Data Protection | Passed |
| Corrupted Data Protection | Passed |
| Last-Known-Good Integrity | Passed |
| Pipeline Recovery | Passed |
| Dashboard Runtime | Passed |
| n8n Functional Integration | Passed |
| Local Docker Deployment | Passed |

## Documentation

- [Technical Architecture](docs/architecture.md)
- [Deployment Guide](docs/deployment.md)
- [Testing and Validation](docs/testing.md)
- [Business Scope](docs/business_scope.md)
- [n8n Credential Setup](docs/n8n_credential_setup.md)
- [Development Progress](docs/progress.md)

## Deployment Status

Local Docker deployment has passed functional validation.

Public VPS deployment remains pending due to an external cloud
provider service disruption.

Fresh installation, container recreation, and actual scheduled
workflow execution require additional validation.

## Security and Data Privacy

- Synthetic data only.
- No confidential company data.
- Environment files excluded from version control.
- Sanitized workflow exports.
- Read-only SQL security guard.
- Authenticated webhooks and onboarding form.
- Local ports bound to loopback interfaces.

MaritimeIQ is a capstone prototype, not a production-certified system.

## Acknowledgements

Initial synthetic data generator, data contracts, and dbt reference
materials were provided by the Hacktiv8 instructor.

MaritimeIQ extends these materials with an independently developed
application and integration architecture.

## Author

Muhammad Ayuvi Laksana Putra

Hacktiv8 Applied AI Engineer Capstone Project 2026.
