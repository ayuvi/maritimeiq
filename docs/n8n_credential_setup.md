# n8n Workflow Credential Setup

Import workflows into n8n and configure credentials.
All repository exports are inactive for safe import.

## WF1 - MaritimeIQ Daily Data Pipeline

- Pipeline Webhook: configure `httpHeaderAuth` credential.
- Notify Pipeline Failure: configure `telegramApi` credential.
- Notify Pipeline Failure: configure Telegram chat ID.
- Trigger Operational Alerts: configure `httpHeaderAuth` credential.

## WF2 - MaritimeIQ Operational Risk Alerts

- Send Operational Alert: configure `telegramApi` credential.
- Send Operational Alert: configure Telegram chat ID.
- Alerts Webhook: configure `httpHeaderAuth` credential.

## WF3 - MaritimeIQ Executive AI Gateway


## WF4 - MaritimeIQ Weekly Executive Briefing

- Send Executive Briefing: configure `smtp` credential.

## WF5 - MaritimeIQ Data Source Onboarding

- Data Source Request Form: configure `httpBasicAuth` credential.
- Send Onboarding Request: configure `smtp` credential.

## Deployment notes

- Configure credentials before publishing workflows.
- Configure internal webhook authentication consistently.
- Review internal service URLs for the deployment environment.
- Verify production form URL after import.
- Never commit real credentials or environment files.
