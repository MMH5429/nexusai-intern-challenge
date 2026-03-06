"""
Task 3: Parallel Data Fetcher
Demonstrates async parallelism by fetching data from three simulated
backend systems (CRM, Billing, Tickets) both sequentially and in parallel.
"""

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


@dataclass
class CustomerContext:
    phone: str
    crm: dict | None = None
    billing: dict | None = None
    tickets: dict | None = None
    data_complete: bool = True
    fetch_time_ms: float = 0.0


# ---------------------------------------------------------------------------
# Mock data sources
# ---------------------------------------------------------------------------

async def fetch_crm(phone: str) -> dict:
    """Simulate CRM lookup (200-400ms). Returns account info."""
    await asyncio.sleep(random.uniform(0.2, 0.4))
    return {
        "phone": phone,
        "name": "Jane Doe",
        "account_id": "ACC-92817",
        "plan": "Unlimited Pro",
        "is_vip": random.choice([True, False]),
        "tenure_months": 34,
    }


async def fetch_billing(phone: str) -> dict:
    """
    Simulate billing system lookup (150-350ms).
    Has a 10% chance of raising TimeoutError to simulate flaky service.
    """
    await asyncio.sleep(random.uniform(0.15, 0.35))

    if random.random() < 0.10:
        raise TimeoutError("Billing system timed out")

    return {
        "phone": phone,
        "balance_due": 47.99,
        "last_payment_date": "2026-02-20",
        "payment_status": random.choice(["current", "overdue"]),
        "auto_pay": True,
    }


async def fetch_tickets(phone: str) -> dict:
    """Simulate ticket history lookup (100-300ms). Returns last 5 complaints."""
    await asyncio.sleep(random.uniform(0.1, 0.3))
    intents = [
        "slow_internet", "billing_dispute", "service_cancellation",
        "dropped_calls", "slow_internet", "sim_activation",
        "billing_dispute", "network_outage",
    ]
    tickets = [
        {
            "ticket_id": f"TKT-{1000 + i}",
            "intent": random.choice(intents),
            "status": random.choice(["resolved", "escalated", "open"]),
            "created": f"2026-02-{10 + i:02d}",
        }
        for i in range(5)
    ]
    return {"phone": phone, "tickets": tickets}


# ---------------------------------------------------------------------------
# Sequential vs Parallel fetching
# ---------------------------------------------------------------------------

async def fetch_sequential(phone: str) -> CustomerContext:
    """Fetch all three data sources one after the other."""
    start = time.perf_counter()

    crm = await fetch_crm(phone)
    billing = await fetch_billing(phone)
    tickets = await fetch_tickets(phone)

    elapsed_ms = (time.perf_counter() - start) * 1000
    return CustomerContext(
        phone=phone,
        crm=crm,
        billing=billing,
        tickets=tickets,
        data_complete=True,
        fetch_time_ms=round(elapsed_ms, 1),
    )


async def fetch_parallel(phone: str) -> CustomerContext:
    """
    Fetch all three data sources concurrently using asyncio.gather.
    If any source fails, the result is None for that source and
    data_complete is set to False.
    """
    start = time.perf_counter()

    results = await asyncio.gather(
        fetch_crm(phone),
        fetch_billing(phone),
        fetch_tickets(phone),
        return_exceptions=True,
    )

    crm_result, billing_result, tickets_result = results
    data_complete = True

    if isinstance(crm_result, BaseException):
        logger.warning("CRM fetch failed: %s", crm_result)
        crm_result = None
        data_complete = False

    if isinstance(billing_result, BaseException):
        logger.warning("Billing fetch failed: %s", billing_result)
        billing_result = None
        data_complete = False

    if isinstance(tickets_result, BaseException):
        logger.warning("Tickets fetch failed: %s", tickets_result)
        tickets_result = None
        data_complete = False

    elapsed_ms = (time.perf_counter() - start) * 1000
    return CustomerContext(
        phone=phone,
        crm=crm_result,
        billing=billing_result,
        tickets=tickets_result,
        data_complete=data_complete,
        fetch_time_ms=round(elapsed_ms, 1),
    )


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

async def main():
    phone = "+1-555-867-5309"

    print("=" * 60)
    print("Task 3: Parallel Data Fetcher — Timing Comparison")
    print("=" * 60)

    # Run sequential
    seq_ctx = await fetch_sequential(phone)
    print(f"\nSequential fetch time: {seq_ctx.fetch_time_ms:.1f} ms")
    print(f"  Data complete: {seq_ctx.data_complete}")

    # Run parallel
    par_ctx = await fetch_parallel(phone)
    print(f"\nParallel fetch time:   {par_ctx.fetch_time_ms:.1f} ms")
    print(f"  Data complete: {par_ctx.data_complete}")

    if seq_ctx.fetch_time_ms > 0 and par_ctx.fetch_time_ms > 0:
        speedup = seq_ctx.fetch_time_ms / par_ctx.fetch_time_ms
        print(f"\nSpeedup: {speedup:.2f}x")

    # Run multiple times to show consistent speedup
    print("\n--- 5-run average ---")
    seq_times, par_times = [], []
    for _ in range(5):
        s = await fetch_sequential(phone)
        seq_times.append(s.fetch_time_ms)
        p = await fetch_parallel(phone)
        par_times.append(p.fetch_time_ms)

    avg_seq = sum(seq_times) / len(seq_times)
    avg_par = sum(par_times) / len(par_times)
    print(f"Avg sequential: {avg_seq:.1f} ms")
    print(f"Avg parallel:   {avg_par:.1f} ms")
    print(f"Avg speedup:    {avg_seq / avg_par:.2f}x")


if __name__ == "__main__":
    asyncio.run(main())
