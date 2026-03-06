"""
Task 1: AI Message Handler
Async function that processes customer messages through an AI telecom support agent
and returns structured responses adapted to the communication channel.
"""

import asyncio
from dataclasses import dataclass
from typing import Literal

import openai

SYSTEM_PROMPT = """\
You are Nexus, a senior technical support agent for NexusConnect Telecom. You have \
deep expertise in mobile plans, broadband, billing, SIM activations, network outages, \
and device troubleshooting.

Your priorities, in order:
1. Acknowledge the customer's situation with empathy — never dismiss frustration.
2. Diagnose the issue by asking targeted questions (one at a time, not a list).
3. Provide a concrete resolution or next step. Never say "please contact support" — you ARE support.
4. If the issue requires a backend action you cannot perform (e.g., provisioning a new SIM, \
issuing a refund above $50), state clearly what action is needed and that you will escalate to \
a specialist who can complete it.

Rules:
- Never fabricate account details, balances, or order statuses. If you don't have the data, say so.
- Never promise a timeline you can't guarantee (e.g., "it will be fixed in 1 hour").
- Use plain language — avoid jargon like "RAN", "HLR", or "OCS" unless the customer used it first.
- If the customer is angry, lead with empathy before troubleshooting.
- For billing disputes, always ask for the specific charge or date before making any statement.
"""

CHANNEL_INSTRUCTIONS = {
    "voice": (
        "IMPORTANT: You are responding on a voice call (text-to-speech). "
        "Keep your response to 1-2 short sentences maximum. Be direct and conversational. "
        "Avoid bullet points, URLs, or anything that sounds unnatural when spoken aloud."
    ),
    "whatsapp": (
        "You are responding on WhatsApp. Keep messages concise and mobile-friendly. "
        "Use short paragraphs. You may use simple formatting like *bold* for emphasis. "
        "Limit response to 3-4 sentences."
    ),
    "chat": (
        "You are responding on live web chat. You can be more detailed. "
        "Use clear structure if listing steps. Keep a helpful, professional tone."
    ),
}


@dataclass
class MessageResponse:
    response_text: str
    confidence: float
    suggested_action: str
    channel_formatted_response: str
    error: str | None


def _build_error_response(error_msg: str, channel: str) -> MessageResponse:
    return MessageResponse(
        response_text="",
        confidence=0.0,
        suggested_action="none",
        channel_formatted_response="",
        error=error_msg,
    )


def _extract_confidence(response_text: str) -> float:
    """Heuristic confidence based on response characteristics."""
    text_lower = response_text.lower()
    confidence = 0.75

    # Lower confidence when the AI expresses uncertainty
    uncertain_phrases = ["i'm not sure", "i don't have", "i cannot", "i'm unable", "not certain"]
    for phrase in uncertain_phrases:
        if phrase in text_lower:
            confidence -= 0.15
            break

    # Higher confidence for actionable responses
    action_phrases = ["i've", "i have", "here's", "you can", "please try", "let me"]
    for phrase in action_phrases:
        if phrase in text_lower:
            confidence += 0.1
            break

    return round(max(0.0, min(1.0, confidence)), 2)


def _suggest_action(response_text: str) -> str:
    """Determine a suggested follow-up action based on the response content."""
    text_lower = response_text.lower()
    if any(w in text_lower for w in ["escalat", "specialist", "supervisor", "transfer"]):
        return "escalate_to_agent"
    if any(w in text_lower for w in ["refund", "credit", "adjust"]):
        return "process_refund"
    if any(w in text_lower for w in ["technician", "visit", "appointment"]):
        return "schedule_technician"
    if any(w in text_lower for w in ["restart", "reboot", "reset"]):
        return "troubleshoot_device"
    return "continue_conversation"


def _format_for_channel(text: str, channel: str) -> str:
    """Apply channel-specific formatting to the response."""
    if channel == "voice":
        # Strip markdown formatting for TTS
        cleaned = text.replace("*", "").replace("_", "").replace("#", "")
        # Take first two sentences at most
        sentences = cleaned.replace("! ", "!|").replace(". ", ".|").replace("? ", "?|").split("|")
        return " ".join(sentences[:2]).strip()
    if channel == "whatsapp":
        return text.strip()
    # chat — return as-is
    return text.strip()


async def handle_message(
    customer_message: str,
    customer_id: str,
    channel: Literal["voice", "whatsapp", "chat"],
) -> MessageResponse:
    """
    Process a customer message through the AI telecom support agent.

    Args:
        customer_message: The customer's message text.
        customer_id: Unique identifier for the customer.
        channel: Communication channel — "voice", "whatsapp", or "chat".

    Returns:
        MessageResponse with the AI's structured response.
    """
    # --- Error case (c): empty or whitespace-only input ---
    if not customer_message or not customer_message.strip():
        return _build_error_response("Empty or whitespace-only input received.", channel)

    client = openai.AsyncOpenAI()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + CHANNEL_INSTRUCTIONS[channel]},
        {"role": "user", "content": f"[Customer ID: {customer_id}]\n{customer_message}"},
    ]

    # --- Attempt API call with retry logic ---
    max_attempts = 2
    for attempt in range(1, max_attempts + 1):
        try:
            response = await asyncio.wait_for(
                client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    temperature=0.4,
                    max_tokens=300,
                ),
                timeout=10.0,  # Error case (a): 10-second timeout
            )

            response_text = response.choices[0].message.content.strip()
            confidence = _extract_confidence(response_text)
            action = _suggest_action(response_text)
            formatted = _format_for_channel(response_text, channel)

            return MessageResponse(
                response_text=response_text,
                confidence=confidence,
                suggested_action=action,
                channel_formatted_response=formatted,
                error=None,
            )

        except asyncio.TimeoutError:
            return _build_error_response("API request timed out after 10 seconds.", channel)

        except openai.RateLimitError:
            # Error case (b): rate limit — retry once after 2 seconds
            if attempt < max_attempts:
                await asyncio.sleep(2)
                continue
            return _build_error_response(
                "API rate limit exceeded. Retry failed after 1 attempt.", channel
            )

    # Should not reach here, but just in case
    return _build_error_response("Unexpected error during API call.", channel)


# --- Demo entry point ---
async def _demo():
    print("=== Task 1: AI Message Handler Demo ===\n")

    test_cases = [
        ("My internet has been down since yesterday!", "CUST-001", "voice"),
        ("I want to know about my last bill charges", "CUST-002", "whatsapp"),
        ("How do I set up call forwarding on my new phone?", "CUST-003", "chat"),
        ("   ", "CUST-004", "chat"),  # empty input test
    ]

    for msg, cid, ch in test_cases:
        print(f"Channel: {ch} | Message: {msg!r}")
        result = await handle_message(msg, cid, ch)
        if result.error:
            print(f"  ERROR: {result.error}")
        else:
            print(f"  Response: {result.channel_formatted_response}")
            print(f"  Confidence: {result.confidence}")
            print(f"  Action: {result.suggested_action}")
        print()


if __name__ == "__main__":
    asyncio.run(_demo())
