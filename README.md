# NexusAI Intern Challenge

## Setup

```bash
pip install -r requirements.txt
```

## Task 1 — AI Message Handler

Async function that processes customer messages through an OpenAI-powered telecom support agent. Handles three error cases: API timeout (10s), rate limiting (retry once after 2s), and empty input validation.

**Requires:** `OPENAI_API_KEY` environment variable.

```bash
python -m task1.handler
```

## Task 2 — Database Schema

PostgreSQL schema and async repository for storing call records.

- `task2/schema.sql` — CREATE TABLE with indexes and constraints
- `task2/repository.py` — `CallRecordRepository` class and analytics query

**Requires:** A running PostgreSQL instance and `asyncpg` installed. The repository expects an `asyncpg.Pool` passed to its constructor.

## Task 3 — Parallel Data Fetcher

Demonstrates async parallelism with three simulated backend services.

```bash
python -m task3.fetcher
```

**Sample timing output:**

```
Sequential fetch time: 821.6 ms
  Data complete: True

Parallel fetch time:   363.3 ms
  Data complete: True

Speedup: 2.26x

--- 5-run average ---
Avg sequential: 745.5 ms
Avg parallel:   333.2 ms
Avg speedup:    2.24x
```

The parallel version is consistently 2x+ faster because `asyncio.gather()` runs all three fetches concurrently — total time equals the slowest single fetch rather than the sum of all three. The billing service has a 10% random timeout chance; the parallel fetcher handles this gracefully using `return_exceptions=True`, returning `None` for the failed source and setting `data_complete=False`.

## Task 4 — Escalation Decision Engine

```bash
pytest task4/ -v
```

All 8 tests pass: one per escalation rule plus two edge cases.

### Rule Conflict Resolution

The escalation rules are evaluated in a fixed priority order, and the **first matching rule wins**. For example, if confidence is 0.90 but intent is `service_cancellation`, Rule 4 (cancellation) is checked before Rule 1 (low confidence) and triggers escalation with reason `"service_cancellation"`. This priority ordering is a deliberate design choice: business-critical rules like cancellation (Rule 4) and customer anger (Rule 2) are evaluated first because their consequences are irreversible (lost customers, brand damage), while statistical signals like confidence scores (Rule 1) are checked later. The function short-circuits on the first match, which also makes the logic predictable and easy to debug — you always know exactly which rule fired.

## Task 5 — Written Design Questions

See [ANSWERS.md](ANSWERS.md).
