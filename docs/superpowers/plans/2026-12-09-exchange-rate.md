# BOT exchange-rate implementation plan

- Test retrieval across 31-day windows, selecting 20 latest distinct observations.
- Test SQLite insertion is atomic and repeatable, preserving decimal values.
- Implement a small standard-library CLI using the BOT authorization token in .env.
- Document setup, usage, choices and submission; sync and verify against the live API.
