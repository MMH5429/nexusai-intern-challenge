# ANSWERS.md — Written Design Questions (Task 5)

## Q1: Partial Transcripts — Query Immediately or Wait?

I would use a hybrid approach: begin lightweight, low-cost lookups on partial transcripts but delay the main AI inference until the utterance is complete. Specifically, as soon as partial STT output contains a recognizable entity — a phone number, account number, or product name — I would kick off the CRM/billing/ticket lookups in parallel so that data is pre-fetched and warm by the time the full transcript arrives. This is cheap (database reads, no LLM calls) and shaves 200-400ms off total response time. However, I would NOT send partial transcripts to the LLM for intent classification or response generation. Partial text is ambiguous ("I want to cancel" could become "I want to cancel my add-on" or "I want to cancel the technician visit"), and generating a response on incomplete input wastes tokens, risks hallucinating intent, and could produce an incorrect or premature response. The tradeoff is memory and compute: we might pre-fetch data for an entity that turns out irrelevant, but this cost is negligible compared to the latency savings. I would use an end-of-utterance signal (silence detection or STT final flag) to trigger the full inference pipeline, with the pre-fetched context already available.

## Q2: Auto-Adding Resolutions to the Knowledge Base — What Could Go Wrong?

**Problem 1: Survivorship bias corrupts the knowledge base.** High CSAT doesn't mean the resolution was correct — it may mean the customer was easy-going, or the agent was friendly. Over 6 months, incorrect or incomplete resolutions accumulate, and the AI starts recommending bad fixes with high confidence because they're in the KB. **Prevention:** Require a second signal beyond CSAT — for example, the issue must not recur for the same customer within 14 days. Add a periodic human review queue where a subject-matter expert audits a random sample (e.g., 10%) of auto-added entries monthly and flags inaccuracies.

**Problem 2: Distribution drift and topic concentration.** Common, easy issues generate more CSAT >= 4 entries, while complex or rare issues are underrepresented. The KB becomes an echo chamber of simple fixes, making the AI worse at hard problems and biasing its suggestions toward trivial answers. **Prevention:** Track intent distribution in the KB vs. actual call distribution. If an intent category has fewer than N entries relative to its call volume, flag it for manual enrichment. Additionally, cap the number of auto-added entries per intent per week so no single topic dominates.

## Q3: "I've been without internet for 4 days, I called 3 times already..."

**Step 1 — Acknowledge and validate.** The AI leads with empathy, not troubleshooting: "I'm really sorry you've been dealing with this for 4 days, and I understand how frustrating it is to have to call multiple times. You shouldn't have to go through this."

**Step 2 — Detect escalation triggers.** The system runs `should_escalate()`. This message hits at least three rules: sentiment is strongly negative (Rule 2), "cancel" indicates `service_cancellation` intent (Rule 4), and 3 prior calls likely mean repeat complaints (Rule 3). Escalation is triggered immediately.

**Step 3 — The AI responds to the customer.** It says: "I can see this has been an ongoing issue and I want to make sure it gets resolved right now. I'm connecting you with a senior specialist who has the authority to fix this and discuss your account. They'll have your full history so you won't need to repeat yourself."

**Step 4 — Handoff to human agent.** The system passes a structured context bundle: the full transcript, the detected intent (`service_cancellation`), sentiment score, the 3 prior ticket IDs with their outcomes, the customer's account/plan info, and a recommended action tag (`retention_risk_high`). This lets the human agent skip the discovery phase and immediately address the root cause and retention offer.

## Q4: Single Most Important Improvement

**Feature: Real-time intent feedback loop with agent corrections.** Currently, the system classifies intent once and acts on it, with no mechanism to learn from mistakes. I would add a lightweight UI where human agents can correct the AI's detected intent after handling an escalated call — a single dropdown that takes 2 seconds. These corrections feed into a fine-tuning pipeline: each week, the corrected examples are used to retrain or prompt-tune the intent classifier. Over time, this closes the gap between what the AI thinks the customer wants and what they actually want, directly reducing unnecessary escalations and improving first-call resolution.

**How to build it:** Add an `agent_corrected_intent` column to `call_records`. Build a simple review interface (even a Slack bot works). Weekly, export correction pairs (original vs. corrected intent) and use them for few-shot prompt updates or classifier fine-tuning.

**How to measure it:** Track the intent correction rate (% of escalated calls where the agent changes the intent). Success means this rate drops from its baseline by at least 30% within 8 weeks, and the overall escalation rate decreases without a corresponding drop in CSAT.
