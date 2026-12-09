# Instructions for AI agents

## Goal and source

- Maintain the Python ETL for the BOT weighted-average interbank USD/THB daily reference rate. Its required endpoint is `/Stat-ReferenceRate/v2/DAILY_REF_RATE/`; do not substitute commercial-bank exchange rates.
- Interpret the requested 20 data points as the latest 20 distinct published daily observations, including earlier calendar dates when needed. Never invent missing observations.
- Keep the required default database path `.venv/bot_api_daily_<English-name>.db`. Preserve existing data and schema unless a migration is explicitly designed and tested.

## Security and data integrity

- Never display, log, commit, publish, or put BOT credentials in examples. Read the local `.env` without showing its contents; keep `.env` and databases ignored by Git.
- Preserve the source decimal precision. Validate source data and keep batch writes transactional and safe to rerun. Make the behavior for corrections explicit.
- Do not publish repositories, send messages, or claim the applicant's personal information without explicit instructions.

## Architecture

- Keep reusable HTTP request and retry behavior in `extract/api_client.py`, reusable SQLite transaction behavior in `load/sqlite_loader.py`, source endpoint paths in `sources.py`, and the base URL and settings in `config.py`.
- Keep source-specific response mapping, validation, and SQL in their respective extract, transform, and load modules. Jobs in `jobs/` coordinate these steps; `cli.py` handles command-line input.
- For new APIs, reuse shared components when their contracts fit; add separate source-specific behavior where needed. Avoid speculative frameworks, duplicated utilities, and unnecessary third-party dependencies.
- Use clear, descriptive names and keep functions small enough to explain. Keep `uv sync` and `uv run python bot_exchange.py` working.

## Verification and documentation

- Run `uv run python -m unittest discover -s tests -v` for changes; add focused tests for new behavior or fixes. Avoid exposing secrets in test output.
- Verify live API behavior only when needed and safe; distinguish a simulated test from a live run. Report failures and unverified claims honestly.
- Keep README.md, guide.html, and NOTES.md consistent with actual code and operational limitations. The job does not schedule itself; do not claim otherwise.
