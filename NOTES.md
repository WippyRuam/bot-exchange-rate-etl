# NOTES

## (a) Purpose
Automate collection of the Bank of Thailand weighted-average interbank THB/USD rate into a local SQLite database for repeatable analysis and reporting.

## (b) Ambiguities and decisions
The requested 20 daily data points are interpreted as the latest 20 published observations, not 20 calendar days, because holidays and weekends may have no published rate. The API is queried in windows of at most 31 days. The date is a primary key; reruns add missing dates and apply source corrections to dates in the latest batch without creating duplicates. Older corrections require a backfill. Rates are stored as text to retain the source decimal precision. The applicant name is provided with `--name`.

## (c) Workflow
The job reads the token from the environment or local `.env`, requests BOT data over HTTPS, validates dates and positive decimal rates, selects the latest 20 distinct observations, and writes them in one SQLite transaction. Incomplete or invalid batches are not loaded. Temporary API failures are retried within a bounded limit.
