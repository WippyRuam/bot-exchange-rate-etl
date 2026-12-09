# BOT Exchange Rate ETL

A small Python data pipeline that collects the **latest 20 published daily USD/THB interbank reference rates** from the Bank of Thailand (BOT) and stores them in SQLite.

Built for the MTS Gold Group Data Analyst & AI Agent Engineer take-home test. The project uses **uv**, Python's standard library, and no third-party runtime packages.

[Getting started](#getting-started) · [How it works](#how-it-works) · [Project structure](#project-structure) · [User guide](guide.html)

> The job runs when invoked. To run it every day, configure an external scheduler; no schedule is installed automatically.

## Overview

| | |
| --- | --- |
| **Source** | [BOT Exchange Rates API](https://portal.api.bot.or.th/portal/catalogue-products/exchange-rates-1) |
| **Dataset** | Weighted-average interbank exchange rate, THB per 1 USD |
| **Output** | SQLite database in `.venv/` by default |
| **Refresh** | Latest 20 published observations; safe to run repeatedly |
| **Requirements** | Python 3.11+, uv, and a BOT Exchange Rates API token |

## Getting started

### 1. Set up the project

Clone the repository and create its virtual environment:

```bash
git clone https://github.com/WippyRuam/bot-exchange-rate-etl.git
cd bot-exchange-rate-etl
uv sync
```

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python first if they are not available.

### 2. Configure your BOT token

Register at the [BOT API portal](https://portal.api.bot.or.th/portal/catalogue-products/exchange-rates-1), subscribe to the **Exchange Rates** product, and obtain a token. Create a file named `.env` in the project root:

```dotenv
api_key=YOUR_BOT_TOKEN
```

Replace the placeholder with your token. The file is ignored by Git; never commit or share it. If the `api_key` environment variable is set, it takes precedence over `.env`.

### 3. Run the ETL

```bash
uv run python bot_exchange.py --name YourEnglishName
```

Replace `YourEnglishName` with your name, using English letters, numbers, underscores, or hyphens. The database is written to:

```text
.venv/bot_api_daily_YourEnglishName.db
```

The command reports the date range and the number of rows inserted or updated. If `--name` is omitted, it uses `APPLICANT_NAME` if set, or `applicant` otherwise.

To use a different database location:

```bash
uv run python bot_exchange.py --name YourEnglishName --db ./data/rates.db
```

For the take-home submission, use the default path inside `.venv`. Copy the generated database before recreating `.venv`, since rebuilding the environment can remove it.

## How it works

```text
BOT API  →  Extract  →  Validate & select  →  Load  →  SQLite
```

1. **Extract:** Request the daily reference-rate endpoint in date windows of up to 31 days, moving backward until 20 distinct published observations are available. Weekends and holidays may have no published rate.
2. **Transform:** Convert dates to Python `date` values and validate rates using `Decimal`. At load time they are serialized to ISO date and decimal text, preserving precision in SQLite.
3. **Load:** Write the batch in a SQLite transaction. Existing dates are updated if BOT changes their rate; reruns do not create duplicate dates.

The database can grow beyond 20 rows over time. Each run revisits only the latest 20 observations, so older source corrections require a separate backfill. If extraction or validation fails, no partial batch is loaded.

### Database schema

Table: `exchange_rates`

| Column | Type | Description |
| --- | --- | --- |
| `period` | `TEXT` | Observation date in ISO format; part of the composite primary key |
| `rate` | `TEXT` | THB per 1 USD, stored as decimal text to preserve precision |
| `pair_id` | `INTEGER` | Foreign key to `currency_pair_master`; part of the primary key |
| `source_id` | `INTEGER` | Foreign key to `rate_source_master`; part of the primary key |

The database also contains:

- `currency_pair_master`: currency codes and units (USD to THB).
- `rate_source_master`: source, rate type, and endpoint path.
- `exchange_rates_denormalized`: reporting table combining each observation with its master data. Both observations and reporting rows carry `pair_id` and `source_id` foreign keys to the master tables; reporting rows are built by joining those keys.

The loader refreshes the reporting table from all stored observations in the same transaction as new rates. These descriptive fields identify the dataset; they are not intraday highs or lows. SQLite stores dates and exact decimal rates as text.

To browse the enriched table:

```sql
SELECT period, base_currency, quote_currency, rate, unit, source_name, rate_type
FROM exchange_rates_denormalized
ORDER BY period DESC;
```

Open the `.db` file with a SQLite browser, then run:

```sql
SELECT period, rate
FROM exchange_rates
ORDER BY period DESC;
```

## Project structure

```text
bot_etl/
├── config.py                    # BOT base URL, project paths, token loading
├── sources.py                   # Endpoint paths
├── extract/
│   ├── api_client.py            # Reusable HTTP client and retries
│   └── bot.py                   # BOT response extraction
├── transform/
│   └── reference_rate.py        # Date and rate validation
├── load/
│   ├── sqlite_loader.py         # Reusable SQLite batch transaction
│   └── reference_rate.py        # Dataset-specific table and SQL
├── jobs/
│   └── bot_exchange_rate_daily.py  # ETL orchestration
└── cli.py                       # Command-line options
bot_exchange.py                  # Entry point
tests/                           # Offline tests
guide.html                       # User guide
AGENTS.md                        # AI agent instructions
NOTES.md                         # Assignment decisions
```

To add a source, reuse the HTTP client and SQLite loader where they fit, then add the source-specific mapping, validation, and schema. Follow the [new API pipeline template](docs/add-api-template.md) for a worked example. A larger deployment would also need orchestration, monitoring, rate-limit coordination, and durable run tracking.

## Architecture documentation

See [architecture.md](docs/architecture.md) for the current ETL and database diagrams, plus a clearly labelled proposal for scaling to more API sources. Interactive Archify HTML diagrams can be downloaded and opened locally.

## Tests

```bash
uv run python -m unittest discover -s tests -v
```

The tests use simulated API responses and temporary databases; they don't need a BOT token. A live run is a separate check of API access.

## Daily scheduling

The job does not start itself. On Windows, create a Task Scheduler task with a daily trigger:

1. Find the full path to `uv.exe` with `Get-Command uv` in PowerShell.
2. Set **Program/script** to that path.
3. Set **Arguments** to `run python bot_exchange.py --name YourEnglishName`.
4. Set **Start in** to the project directory, then test the task manually.

Choose a time after BOT publishes the data and configure missed-run behavior for your computer. For ongoing operation, use a durable `--db` location, monitor failures and stale dates, and maintain tested SQLite backups.

## Troubleshooting

| Problem | Check |
| --- | --- |
| Missing `api_key` | Check `.env` or the environment variable without displaying the token. |
| HTTP 401 or 403 | Check the token and Exchange Rates subscription. |
| Network or server failure | Check connectivity and retry later. Temporary failures are retried up to twice; each request has a 30-second timeout. |
| Zero rows changed | This is normal when an earlier run already saved the same observations. |

## Submission

The repository should be public and must not include credentials. Attach the generated database separately, and provide your own AI tool, approximate time spent, and MBTI result in the email. See [NOTES.md](NOTES.md) for the project decisions and [guide.html](guide.html) for the user guide.
