# Globex Incident Postmortem — BUG-123 Cascade

**Author:** Priya Sharma (Acme Payments)  
**Date:** 2026-07-28  
**Related ticket:** BUG-123  
**Customer:** Globex (ops@globex.com — Jordan Lee)  
**Commercial impact:** $50,000 expansion deal at risk (Attio deal stage: Negotiation)

## Summary

On 2026-07-27 Globex production checkout began failing when the payment provider retried webhooks within a 2-second window. The race lives in our non-idempotent webhook handler. Linear ticket BUG-123 tracks the fix. Slack #incidents owns the feature-flag coordination (`payments.v2_webhook`). Gmail thread `thread-globex-escalation` is the customer channel.

## Timeline

| Time (UTC) | Event |
|---|---|
| 2026-07-27 14:00 | First Globex checkout failures observed |
| 2026-07-28 09:00 | Marcus Wei files BUG-123 |
| 2026-07-29 09:15 | Jordan Lee (Globex) emails support@acme.dev |
| 2026-07-29 10:00 | Priya Sharma claims BUG-123 in Slack #incidents |
| 2026-07-31 08:05 | Second Globex email — deal hold confirmed |
| 2026-07-31 09:30 | Priya: patch ready in PR #884, blocked on flag |
| 2026-08-01 | Linear due date for BUG-123 |

## Root cause

Webhook handler assumed at-most-once delivery. Provider retries violated that. Concurrent updates to the payment intent row created a partial commit visible as a failed checkout.

## Fix plan

1. Make webhook handler idempotent (dedupe key = provider event id).
2. Gate rollout behind `payments.v2_webhook`.
3. Soak in staging, then prod flip (Sam Okonkwo owns flag).
4. Notify Globex via Gmail thread once green.

## Why this outranks other work

Per Acme Priority Playbook: customer-blocking + open revenue > polish tickets (e.g. BUG-118 dark mode). BUG-99 is already resolved and must not surface as current priority.

## Entities that must link across systems

- Person: **Priya Sharma** (Linear assignee, Slack author, Gmail sender, Attio person)
- Company: **Globex** (Attio company + deal, Gmail domain, Slack/Linear references)
- Ticket: **BUG-123** (Linear id, referenced in Slack, Gmail, Attio, this doc)

## Detailed appendix (padding for huge-PDF ingestion test)

The sections below intentionally expand this document past 50 pages when rendered
to PDF, so we can honestly answer the hackathon form field "Did you try ingesting
huge PDFs?" with yes — and show page/size handling in our ingest path.

### Appendix A — Webhook state machine notes

Idempotency requires a durable event log. We store `(provider, event_id)` with a
unique constraint and short-circuit duplicates. Retries that arrive while the
original is in-flight must wait on a row-level lock, not create a second intent.

### Appendix B — Feature flag rollout checklist

- [ ] Staging flag on
- [ ] Synthetic checkout suite green
- [ ] Globex sandbox replay
- [ ] Prod flag on at 2026-08-01 16:00 UTC
- [ ] Monitor payment_success_rate for 2h
- [ ] Customer email to Jordan Lee

### Appendix C — Cross-source retrieval examples

Questions that should require multi-hop:

1. Who filed BUG-123, which project are they on, and what did they say in Slack about the fix?
2. What should I work on next and why (revenue + customer urgency + due date)?
3. Is Priya Sharma the same person across Gmail, Slack, Linear, and Attio?

### Appendix D — Filler technical narrative (page bulk)

The remaining appendix pages repeat structured technical notes so the rendered
PDF crosses the huge-document threshold without inventing a second product story.
Each block references BUG-123 / Globex / Priya so entity extraction stays dense.
