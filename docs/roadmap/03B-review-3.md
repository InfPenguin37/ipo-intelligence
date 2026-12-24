# Phase 3B corrective pass 3 review

Independent review at `ee2c24e` requested changes. The earlier full suite passed 115 tests in 5.97 seconds. The following were reproduced independently using disposable data.

| ID | Baseline behavior | Required behavior |
| --- | --- | --- |
| R01 | A partial refresh erased the listing date in historical coverage. Eligible final checkpoints fell from one to zero. | Preserve the accepted date and checkpoint. |
| R02 | Fallback → provider → fallback suppressed both identities. | Keep the established IPO operational. |
| R03 | Two provider IDs sharing a detail URL were merged. | Expose the conflict for explicit review. |
| R04 | A forecast without frozen decision evidence entered official accuracy. | Preserve it and exclude it from official metrics. |

Implementation evidence is tracked in [continuity](03-continuity.md). Independent recommendation and Joy's acceptance remain pending.
