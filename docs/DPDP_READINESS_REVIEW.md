# Crosslore privacy and DPDP readiness review

**Status: engineering readiness review — not a legal opinion or a declaration of DPDP Act compliance.** This document records implementation controls and launch blockers as of 22 December 2026. Have Indian privacy counsel review the product, notices, contracts, actual data flows and current rules before representing the service as compliant.

## Current engineering controls found in the codebase
- Account authentication, session records and session revocation.
- User profile visibility and block controls; member content is not universally public.
- A consent-preference API with append-only history for personalised recommendations, product analytics and marketing email.
- A data-rights API exists; verify its exact scope and operational fulfilment before advertising deletion/export rights.
- Optional S3-compatible object storage with short-lived signed downloads for profile photos, post media and resumes. Existing database-backed media remains supported when storage is not configured.
- Transactional email outbox records delivery state and retries; successful email bodies are cleared.
- Conservative retention task removes expired/used email tokens and terminal email queue records only.

## Must be completed before production launch
1. **Data inventory and purpose map:** document every personal-data field, source, purpose, lawful basis, recipient, processor, retention period, transfer location and deletion path. Include profile data, messages, posts/media, resumes, analytics, logs, payment records, AI prompts/outputs and support tickets.
2. **Notice and consent:** publish a plain-language, purpose-specific notice at collection; distinguish necessary processing from optional processing; capture notice version, timestamp, source and proof of affirmative action. Make withdrawal as easy as grant. Current consent API is only a preference ledger and is not proof that all product screens obtain valid consent.
3. **Rights workflow:** operationalise access, correction, erasure, grievance and nomination requests with identity verification, deadlines, escalation, audit trail and exceptions. Test cascading deletion across backups, object storage, search indexes, analytics and processors.
4. **Children:** establish age screening and a counsel-approved process for verifiable parental consent and restrictions if the service is likely to process children's data. Do not infer age from profile content.
5. **Security safeguards:** complete threat modelling, least-privilege access, encryption/key rotation, secrets management, vulnerability testing, incident logging, backup restore tests, access reviews and vendor security assessments. Signed URLs must remain short-lived and private.
6. **Breach response:** create a documented incident playbook, internal escalation tree, evidence preservation, processor notification clauses and regulator/data-principal notification workflow aligned with applicable law and rules.
7. **Processors and transfers:** execute data-processing agreements with hosting, email, analytics, AI, storage and support providers; map data locations and cross-border transfers; configure region choices where available.
8. **Retention schedule:** define a purpose-based schedule for every dataset, including inactive accounts, messages, resumes, posts, moderation evidence, financial records, logs and backups. Implement deletion jobs only after policy/legal approval and test them on staging.
9. **Governance:** designate a grievance contact, publish contact details and escalation timelines, train staff, maintain processing records, and review the policy at least annually and after material product changes.

## Operational configuration still required
- Configure private S3-compatible bucket credentials and lifecycle/backup policies. No bucket is created by this repository change.
- Configure SMTP and run `python -m app.workers.email_worker` as a separate persistent background worker.
- Run `alembic upgrade head` from the backend directory during deployment before starting web workers.
- Configure `SENTRY_DSN` for exception tracking and an external uptime monitor against `/api/v1/health` and `/api/v1/ready`.
- Run `python -m app.workers.retention_worker` daily as a scheduled job. Review the retention schedule before adding deletion of user content.
- Use a shared Redis deployment and authenticated private network if multiple API instances need cross-instance WebSocket fan-out; the current direct-message socket hub is process-local.

## Important limitations
- Direct-message WebSockets use Redis pub/sub across API instances when REDIS_URL is configured; without Redis they fall back to process-local delivery. Configure and monitor a shared Redis service for multi-instance production.
- No Sentry project, uptime monitor, database alert policy, storage bucket, SMTP account or external processor agreement is provisioned by source code.
- This is not a certification, legal review, or guarantee of DPDP compliance.
