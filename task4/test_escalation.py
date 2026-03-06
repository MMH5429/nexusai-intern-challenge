"""
Task 4: Pytest test cases for the escalation decision engine.
Run with: pytest task4/ -v
"""

import sys
import os

# Ensure project root is on the path so imports resolve
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from task3.fetcher import CustomerContext
from task4.escalation import should_escalate


def _make_context(
    is_vip=False,
    payment_status="current",
    ticket_intents=None,
    data_complete=True,
    crm=True,
    billing=True,
):
    """Helper to build a CustomerContext with controlled test data."""
    crm_data = {"is_vip": is_vip} if crm else None
    billing_data = {"payment_status": payment_status} if billing else None
    tickets_data = None
    if ticket_intents is not None:
        tickets_data = {
            "tickets": [{"intent": i, "status": "open"} for i in ticket_intents]
        }
    return CustomerContext(
        phone="+1-555-000-0000",
        crm=crm_data,
        billing=billing_data,
        tickets=tickets_data,
        data_complete=data_complete,
        fetch_time_ms=150.0,
    )


class TestEscalationRules:
    def test_rule1_low_confidence(self):
        """Low confidence (< 0.65) should escalate because the AI is not
        sure enough to handle the request without human oversight."""
        ctx = _make_context()
        escalate, reason = should_escalate(ctx, confidence_score=0.50, sentiment_score=0.0, intent="billing_inquiry")
        assert escalate is True
        assert reason == "low_confidence"

    def test_rule2_angry_customer(self):
        """Strongly negative sentiment (< -0.6) should escalate because
        an angry customer needs human empathy and authority to resolve."""
        ctx = _make_context()
        escalate, reason = should_escalate(ctx, confidence_score=0.90, sentiment_score=-0.8, intent="billing_inquiry")
        assert escalate is True
        assert reason == "angry_customer"

    def test_rule3_repeat_complaint(self):
        """Three or more tickets with the same intent indicates a recurring
        unresolved issue that automated handling has failed to fix."""
        ctx = _make_context(ticket_intents=["slow_internet", "slow_internet", "slow_internet", "billing_dispute"])
        escalate, reason = should_escalate(ctx, confidence_score=0.90, sentiment_score=0.0, intent="slow_internet")
        assert escalate is True
        assert reason == "repeat_complaint"

    def test_rule4_service_cancellation(self):
        """Service cancellation must always escalate because it's a high-value
        retention opportunity that requires human negotiation skills."""
        ctx = _make_context()
        escalate, reason = should_escalate(ctx, confidence_score=0.99, sentiment_score=0.5, intent="service_cancellation")
        assert escalate is True
        assert reason == "service_cancellation"

    def test_rule5_vip_billing_overdue(self):
        """VIP customers with overdue billing need priority human attention
        to prevent churn of high-value accounts."""
        ctx = _make_context(is_vip=True, payment_status="overdue")
        escalate, reason = should_escalate(ctx, confidence_score=0.90, sentiment_score=0.0, intent="billing_inquiry")
        assert escalate is True
        assert reason == "vip_billing_overdue"

    def test_rule6_incomplete_data_low_confidence(self):
        """When data sources are missing and confidence is below 0.80,
        the AI lacks enough context to respond reliably."""
        ctx = _make_context(data_complete=False)
        escalate, reason = should_escalate(ctx, confidence_score=0.70, sentiment_score=0.0, intent="billing_inquiry")
        assert escalate is True
        assert reason == "incomplete_data_low_confidence"

    def test_edge_no_escalation(self):
        """A calm customer with high confidence and complete data should NOT
        escalate — this is the ideal AI-handled scenario and proves the
        function doesn't over-escalate."""
        ctx = _make_context(ticket_intents=["slow_internet", "billing_dispute"])
        escalate, reason = should_escalate(ctx, confidence_score=0.90, sentiment_score=0.2, intent="data_usage")
        assert escalate is False
        assert reason == "no_escalation"

    def test_edge_rule4_overrides_high_confidence(self):
        """Even with perfect confidence (0.99) and positive sentiment,
        service_cancellation must still escalate. This tests that Rule 4
        is truly unconditional and cannot be overridden by other signals."""
        ctx = _make_context(is_vip=False, ticket_intents=[])
        escalate, reason = should_escalate(ctx, confidence_score=0.99, sentiment_score=0.9, intent="service_cancellation")
        assert escalate is True
        assert reason == "service_cancellation"
