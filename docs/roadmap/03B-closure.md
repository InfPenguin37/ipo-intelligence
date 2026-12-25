# Phase 3B structural closure

The independent review at `e62e49d` requested further corrections. This extends corrective pass 3. Use this plan as the active implementation reference. Preserve all prior review evidence.

| Order | Sections | Required result |
| --- | --- | --- |
| 1 | C01–C05 | One point-in-time identity and accepted calendar state across all consumers |
| 2 | C06–C09 | Shared opportunities, eligibility, metrics, settlements and exports |
| 3 | C10–C12 | Dated collection and quality rules with atomic corrections |
| 4 | C13–C17 | Consumer parity, 96 replay cases, original schemas, recovery and scaling |
| 5 | C18–C19 | Full verification, reconciled operating docs and acceptance register |
| 6 | A34–A35 | Astra review, Joy acceptance, separately authorized PR update and merge |

Read the [roadmap](README.md), [continuity](03-continuity.md), [acceptance register](03B-acceptance.md), [state contract](03B-closure-01-state.md), [eligibility](03B-closure-02-eligibility.md), [quality](03B-closure-03-quality.md), and [validation](03B-closure-04-validation.md). Earlier plans are historical. Record test IDs, outcomes, remaining gaps and commit references under each acceptance criterion. Mandatory unfinished items keep closure open. Only Joy can defer them.

Use the existing `ipo-intel` Conda environment, temporary SQLite databases and synthetic data. Keep separate commits, report live and simulated evidence individually, preserve historical payloads and identifiers, and leave ML and forecasts deferred. Local implementation authorization covers neither publishing nor merging. The next phase is 3C only after 3B acceptance and merge and separate authorization.
