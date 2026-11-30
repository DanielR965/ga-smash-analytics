# Georgia Smash Analytics

![tests](https://github.com/DanielR965/ga-smash-analytics/actions/workflows/tests.yml/badge.svg)

Ask questions about the Georgia Super Smash Bros. Ultimate scene in plain English and get answers from real tournament data. A language model writes the SQL, guardrails check it, and an eval set measures how often it gets the right answer.

**Live app:** LINK_HERE

![screenshot](docs/screenshot.png)

## What it does

1. **Pipeline:** `fetch_tournaments.py` pulls 12 months of Georgia Ultimate tournaments from the start.gg GraphQL API into a single DuckDB file.
2. **Ask the Data:** `app.py` (Streamlit) takes a question. `ask.py` sends it to Gemini with the schema, validates the SQL it writes, runs it on a read-only connection, and shows the result plus the SQL used.
3. **Evals:** `evals.py` runs 15 questions with hand-written gold SQL and compares the result sets.

## Data

| Table | Rows | One row per |
|---|---|---|
| `tournaments` | 626 | tournament (`name`, `start_at`, `num_attendees`) |
| `events` | 578 | main Ultimate singles bracket of a tournament (`num_entrants`) |
| `entrants` | 11,018 | player in an event (`seed`, `placement`, `gamer_tag`) |

2,533 distinct players. `gamer_tag` is each player's *current* tag, so players are identified by `player_id`.

## Guardrails

The model's SQL is untrusted, so there are three independent layers:

1. **`validate_sql`:** exactly one statement, `SELECT`/`WITH` only, and every table must be on an allowlist. The allowlist uses DuckDB's own parser (`get_table_names`), not regex.
2. **Read-only connection:** writes fail even if a query gets past validation.
3. **External access disabled:** a test showed that a read-only connection could still read arbitrary local files with `read_text('...')`. Setting `enable_external_access = false` closed that. The test was written first, failed, and then the fix made it pass.

Results are capped at 200 rows. If the SQL fails validation or errors, the model gets one retry with the error message.

## Evals

15 questions, from simple counts to three-table joins, anti-joins, and CTEs. Each has gold SQL. A case passes if the model's result set matches the gold result set: row order is ignored, duplicates count, and floats are rounded to 2 decimals.

**Result: 15/15 on two consecutive runs** with the final prompt (answered by gemini-3.5-flash-lite).

How the prompt got there:

| Change | Score | What failed |
|---|---|---|
| Add note: players can share tags, show a tag with `MAX(gamer_tag)` | 14/15 | Model added a `gamer_tag` column nobody asked for |
| Only include a tag if the question asks for it | 14/15 | Model added `start_at >= CURRENT_TIMESTAMP - INTERVAL '12 months'` because the prompt says "past 12 months" |
| State that all rows are already inside the data window | 15/15 | |

## Findings

- **Prompt notes leak into SQL.** Every sentence in the system prompt is something the model may act on. Both regressions above came from helpful-sounding context, and the evals caught both.
- **A gold query that returns 0 rows passes trivially.** One original case asked for players with multiple tags, but the data only stores current tags, so the gold answer was empty and any empty answer "passed". The case was replaced with one that returns 92 rows. Lesson: look at what the gold query returns, not just whether it runs.
- **The retry never worked at first.** After `generate_sql` started returning `(sql, model)`, the retry line still assigned the tuple to `sql`, so every retry crashed. Found while reviewing the code; fixed.
- **Free-tier model reliability matters.** gemini-3.5-flash returned 503/504/429 on most calls, so flash-lite is the primary model and flash the fallback. Every result records which model answered.
- **Upsets are trickier than `placement < seed`.** Placements are tied (two 5ths, four 9ths...), so that rule counts 6,226 "upsets" out of ~10.9k entrants. A better measure compares against the expected placement for a seed.
- **Limitations:** exact matching is strict about column count, order, and types, so the questions name the columns they want. At 15/15 the set is too easy to show prompt improvements; harder cases are next.

## Run locally

```bash
git clone https://github.com/DanielR965/ga-smash-analytics.git
cd ga-smash-analytics
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # add your GEMINI_API_KEY
.venv/bin/streamlit run app.py  # the app
.venv/bin/python evals.py       # evals (uses the API)
.venv/bin/pytest -v             # guardrail tests (no API calls)
```

`ga_smash.duckdb` is committed, so you don't need a start.gg token unless you want to refetch data.

## Tech

Python, DuckDB, start.gg GraphQL API, Google Gemini (`google-genai`), Streamlit, pytest, GitHub Actions.
