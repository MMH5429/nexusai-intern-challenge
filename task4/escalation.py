"""
Task 4: Escalation Decision Engine
Determines whether the AI should handle a customer interaction or escalate to a human agent.
"""

from task3.fetcher import CustomerContext


def should_escalate(
    context: CustomerContext,
    confidence_score: float,
    sentiment_score: float,
    intent: str,
) -> tuple[bool, str]:
    """
    Decide whether to escalate a customer interaction to a human agent.

    Rules are evaluated in priority order. The first matching rule triggers
    the escalation. This means more specific / critical rules are checked
    first (e.g., service cancellation is always escalated regardless of
    confidence).

    Args:
        context: CustomerContext with crm, billing, and ticket data.
        confidence_score: AI confidence in its response (0-1).
        sentiment_score: Customer sentiment (-1 to 1).
        intent: Detected intent string.

    Returns:
        (should_escalate: bool, reason: str)
    """
    # Rule 4: service_cancellation always escalates (highest business impact)
    if intent == "service_cancellation":
        return True, "service_cancellation"

    # Rule 2: angry customer — sentiment below -0.6
    if sentiment_score < -0.6:
        return True, "angry_customer"

    # Rule 1: low AI confidence
    if confidence_score < 0.65:
        return True, "low_confidence"

    # Rule 3: repeat complaint — same intent 3+ times in ticket history
    if context.tickets and context.tickets.get("tickets"):
        intent_count = sum(
            1 for t in context.tickets["tickets"] if t.get("intent") == intent
        )
        if intent_count >= 3:
            return True, "repeat_complaint"

    # Rule 5: VIP customer with overdue billing
    if (
        context.crm
        and context.crm.get("is_vip")
        and context.billing
        and context.billing.get("payment_status") == "overdue"
    ):
        return True, "vip_billing_overdue"

    # Rule 6: incomplete data with moderate confidence
    if not context.data_complete and confidence_score < 0.80:
        return True, "incomplete_data_low_confidence"

    return False, "no_escalation"
