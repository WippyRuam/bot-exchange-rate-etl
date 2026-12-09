# Architecture: BOT exchange-rate ETL

This document separates **what exists today** from a **proposed direction** for a larger multi-source platform. The proposed components are not installed or running.

## Diagrams

The following interactive diagrams were generated with [Archify](https://github.com/tt-a1i/archify). Download the HTML file and open it in a browser; GitHub displays HTML source rather than executing it.

- [Current ETL architecture](architecture/current.html) — source-backed view of the existing code.
- [Current SQLite database](architecture/database.html) — physical tables, columns, keys and relationships.
- [Proposed scale-out architecture](architecture/proposed.html) — an illustrative target, not an implementation.

The source-backed diagrams reference repository revision `b20145e6bc5f7055458f23225541b45ba51aa4dd`. Their editable Archify JSON files are alongside the HTML. Source links describe that revision; update the diagrams when the implementation changes.

## Current ETL

```mermaid
flowchart LR
    U[Operator] -->|uv run| CLI[CLI]
    CLI --> J[Daily reference-rate job]
    J --> E[Extract and HTTP retry]
    E -->|HTTPS GET| BOT[Bank of Thailand API]
    BOT --> E
    E --> T[Transform: date and Decimal validation]
    T --> J
    J --> L[SQLite load and reporting refresh]
    L --> DB[(SQLite file)]
```

- **Entry and settings:** `bot_exchange.py` starts `bot_etl/cli.py`. The CLI reads a token from the `api_key` environment variable or `.env`, chooses the database path, and invokes the job. Credentials are not part of the database or diagram.
- **Extract:** the job walks backward through 31-day windows until it has 20 distinct published dates. The HTTP client has a 30-second timeout and bounded retries for transient failures. It does not coordinate a shared per-provider quota across processes.
- **Transform:** date strings become Python `date` values, rates become `Decimal`, and dates and positive finite rates are validated. SQLite receives ISO date text and decimal text to preserve precision.
- **Load:** the loader migrates the known legacy schema if necessary, upserts observations, and refreshes the reporting table within a SQLite transaction. The observation identity is `(period, pair_id, source_id)`.
- **Execution:** runs are started by a person or separately configured scheduler. No scheduler, service, central queue, run-history store, or alerting is provided by this repository.

### Current database architecture

```mermaid
erDiagram
    currency_pair_master ||--o{ exchange_rates : identifies
    rate_source_master ||--o{ exchange_rates : identifies
    currency_pair_master ||--o{ exchange_rates_denormalized : describes
    rate_source_master ||--o{ exchange_rates_denormalized : describes
    currency_pair_master {
        INTEGER pair_id PK
        TEXT base_currency
        TEXT quote_currency
        TEXT unit
    }
    rate_source_master {
        INTEGER source_id PK
        TEXT source_name
        TEXT rate_type
        TEXT endpoint_path UK
    }
    exchange_rates {
        TEXT period PK
        TEXT rate
        INTEGER pair_id PK,FK
        INTEGER source_id PK,FK
    }
    exchange_rates_denormalized {
        TEXT period PK
        TEXT rate
        INTEGER pair_id PK,FK
        INTEGER source_id PK,FK
        TEXT base_currency
        TEXT quote_currency
        TEXT unit
        TEXT source_name
        TEXT rate_type
    }
```

`currency_pair_master` also has a unique constraint on `(base_currency, quote_currency)`. The composite key for each observation/reporting row is `(period, pair_id, source_id)`. Both observation and reporting tables reference the master tables. The reporting table is **materialized**: the loader joins observations to masters and writes a copy during each ETL transaction. There is no direct foreign key from the reporting table to `exchange_rates`, and changes made outside the loader can leave it out of sync until the loader runs again. Foreign-key enforcement is enabled by this application on its SQLite connection; other clients must enable it on their own connections.

The master values identify the BOT interbank USD/THB reference-rate series. They do not provide daily trading highs, lows, or other currency observations. Rates and dates use `TEXT` because SQLite has no dedicated date or exact-decimal storage type. Cast for approximate numeric SQL calculations; use a decimal-capable application for exact arithmetic.

## Proposed scaling direction — not implemented

The design below is a progression, not a claim that the current project can run thousands of APIs.

1. **More sources, one process:** introduce source definitions for base URL, endpoint, credential reference, rate-limit policy, pagination and schedule. Reuse adapters for providers with compatible contracts; keep dataset-specific validation and load rules explicit. Existing `sources.py` contains endpoint constants, not a registry. Current loaders and IDs are specific to BOT USD/THB and need redesign before onboarding unrelated series.
2. **Reliable scheduled runs:** add a scheduler and durable run records with source, window, status, attempts, counts, errors and timestamps. Add source freshness and failure alerts, backfill controls, and a documented correction policy. Inject secrets at runtime from a suitable secret store; never put them in source definitions or logs.
3. **Concurrent execution:** introduce workers only when needed, with a shared rate limiter scoped to the provider's actual quota key (for example account or credential). Every HTTP attempt, including retries and backfills, must acquire a permit. Respect `Retry-After`; enforce budgets across all processes and leave capacity for other clients sharing the account. Bound concurrency, retry queues and backfill workloads.
4. **Shared persistence when justified:** SQLite is suitable for the current local single-writer batch. For sustained concurrent writes or multiple machines, evaluate a transactional shared database such as PostgreSQL. Keep stable source and pair keys, exact decimal semantics, composite uniqueness, schema migrations, backups and tested restore procedures. Consider a reporting view or an explicitly refreshed materialization with a consistency policy.

A scheduler requests work; workers execute source-specific ETL; the rate limiter grants permission before requests; workers write validated results to shared storage. The orchestrator and workers emit run status and metrics to observability. If a queue is later needed, define delivery semantics and use idempotent writes; a queue alone does not guarantee exactly-once processing.

## Operational checks

- **Freshness:** compare the latest published observation with the provider's release calendar; do not assume a row exists for every calendar day.
- **Completeness and quality:** count fetched, valid, rejected, inserted and updated records per source and window. Detect gaps and changes using provider-specific rules.
- **Failure and recovery:** alert on failed or stale jobs, limit retries, preserve error context without tokens, and make historical backfills resumable.
- **Storage:** keep production data outside disposable environments, schedule SQLite-consistent backups, and test restores.
- **Security:** use least-privilege credentials, encrypt and rotate secrets according to the deployment, and restrict access to stored data and logs.

Current tests exercise validation, retry behavior, atomic writes, migration and master relationships; they do not demonstrate distributed scheduling, quota coordination, or production-scale throughput.
