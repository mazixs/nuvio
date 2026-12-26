# ADR-003: Server-rendered platform overview

## Status

Accepted.

## Context

Operators need to compare Telegram deliveries across six platforms, then investigate an individual platform or a user. The previous home page calculated retention, cohorts, surveys and other historical metrics on every visit. Its charts also required a third-party script.

The bot records a download request when it recognises a link and records delivery after Telegram confirms a send. These events have no shared request identifier. A cancellation, a later delivery or a repeated send can change the relationship between the two counts.

## Decision

Use the existing FastAPI and Jinja2 stack. Render the overview, comparison table, chart values and SVG layers on the server. Links carry the period and platform so that reloads and language changes keep the selection. Local JavaScript adds hover feedback and pins individual bar values. The assets require no third-party requests.

Read the overview in one SQLite snapshot via the database worker. Use 24 hourly buckets or 7 or 30 daily buckets in UTC, including the current partial bucket. Compare deliveries with the preceding full set of buckets. A missing baseline has no percentage. Count unique requesters separately across platforms because the same person can use more than one.

Keep the historical report on the Analytics tab and leave the authenticated `/api/summary` contract intact. Count low ratings from the complete score distribution, including zero and votes without comments. Only the comment list is capped at ten.

## Consequences

The overview needs no database migration. It reports requests, requesters and confirmed deliveries independently. Success and cache-hit rates would require additional event instrumentation. The SVG uses a fixed layer for each platform. Adding a platform requires updating the query, template, illustration and tests together.
