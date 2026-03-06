"""
Task 2: CallRecordRepository
Async database access layer for the call_records table using asyncpg.
"""

import asyncpg


class CallRecordRepository:
    """Async repository for reading and writing call_records."""

    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def save(self, call_data: dict) -> int:
        """
        Insert a new call record and return its id.

        Expected keys in call_data:
            customer_phone, channel, transcript, ai_response, intent,
            outcome, confidence, csat_score (nullable), duration_secs
        """
        query = """
            INSERT INTO call_records
                (customer_phone, channel, transcript, ai_response, intent,
                 outcome, confidence, csat_score, duration_secs)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING id
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchval(
                query,
                call_data["customer_phone"],
                call_data["channel"],
                call_data["transcript"],
                call_data["ai_response"],
                call_data.get("intent"),
                call_data["outcome"],
                call_data["confidence"],
                call_data.get("csat_score"),
                call_data["duration_secs"],
            )
        return row

    async def get_recent(self, phone: str, limit: int = 5) -> list:
        """
        Return the most recent `limit` call records for the given phone number.
        Results are ordered newest-first.
        """
        query = """
            SELECT id, customer_phone, channel, transcript, ai_response, intent,
                   outcome, confidence, csat_score, created_at, duration_secs
            FROM call_records
            WHERE customer_phone = $1
            ORDER BY created_at DESC
            LIMIT $2
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, phone, limit)
        return [dict(row) for row in rows]


async def get_low_resolution_intents(pool: asyncpg.Pool) -> list[dict]:
    """
    Return the top 5 intent types with the lowest resolution rate in the
    last 7 days, along with their average CSAT score.

    Resolution rate = count of 'resolved' / total for that intent.
    """
    query = """
        SELECT
            intent,
            COUNT(*) AS total_calls,
            ROUND(
                COUNT(*) FILTER (WHERE outcome = 'resolved')::NUMERIC / COUNT(*),
                3
            ) AS resolution_rate,
            ROUND(AVG(csat_score)::NUMERIC, 2) AS avg_csat
        FROM call_records
        WHERE created_at >= NOW() - INTERVAL '7 days'
          AND intent IS NOT NULL
        GROUP BY intent
        HAVING COUNT(*) >= 1
        ORDER BY resolution_rate ASC
        LIMIT 5
    """
    async with pool.acquire() as conn:
        rows = await conn.fetch(query)
    return [dict(row) for row in rows]
