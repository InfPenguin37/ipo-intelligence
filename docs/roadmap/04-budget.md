# Phase 4 cost and resource model

Hard requirements are ₹0, no payment card, no expiring credits, no automatic charges and provider-enforced behavior when arbitrary public traffic exceeds free capacity. The local rehearsal requires no new service. Hosted operation remains unverified. See [dated provider evidence](04-architecture.md).

## Projected monthly workload

| Profile | Daytime checks | Full-day checks | Physical source request upper estimate | Reader requests | Uncached / cached total transfer bytes | Publication candidates | Standard Linux private runner compute value |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Normal | 3,960 | 8,640 | 1,684 | 4,500 | 1,079,552,000 / 615,296,000 | 243 | USD 23.760 |
| Busy | 4,092 | 8,928 | 6,834 | 55,800 | 10,899,046,400 / 4,908,953,600 | 347 | USD 24.552 |
| Stress | 4,092 | 8,928 | 19,944 | 558,000 | 91,478,515,712 / 29,711,040,512 | 460 | USD 24.552 |
| Viral | 4,092 | 8,928 | 19,944 | 9,393,000 | 1,539,004,915,712 / 499,252,416,512 | 460 | USD 24.552 |

These are scenario estimates from hosting_budget.workload with one rounded minute per daytime check at the documented standard Linux 2-core SKU, before retries at job-launch level. More than one billable minute makes the runner option less favorable. The cost of a normal private GitHub Standard runner workload would exceed the currently documented $12 included compute usage. The calculation is a comparison, not an actual charge. [GitHub billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) · [Runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing)

Each reference publication candidate represents one daily update plus potentially one per market window and operator update. The independent reader requires zero database rows per HTTP request. If a hosting platform builds for every issuer update or retains immutable deployments, treat the larger count and retention as additional failure modes. Compare both monthly totals and daily peaks. The budget CLI accepts measured document bytes, backup bytes, runtime, installation footprint, retained monthly database bytes and peak WAL bytes. Defaults are planning assumptions. No cache benefit is required to evaluate the compulsory zero-charge protections.

Synthetic Phase 3D.1 supplied 41 CLI calls and 26 physical mocked HTTP requests over one full IPO lifecycle, and 53 physical requests in the ordinary bidding-day exercise. The model includes fallback, retries and a conservative robots allowance separately. Scheduler wake-ups and upstream requests are separate. Real source permission and latency remain pending.

## Quota policy

Compare prospective use against every applicable limit. A current period has a measured instant, period start, reset instant and freshness bound. Round up to the billable increment. Add shared usage, in-flight and possibly consumed local work, reporting lag and recovery headroom. An exact allowance exhaustion stops dispatch. At 70% warn. At 85% hold optional work, while verified capacity can serve essential work and recovery. Retain last usable dated publication through safe service paths and keep independent local work available. Missing or stale accounting blocks the affected operation. Provider status, allowed traffic and spending controls require independent verification.

The reference journal's reservation and completion cover simulated operations. A stopped worker can leave consumption uncertain until reset. Never release it solely because the worker exited. If actual provider meters already include these jobs, reconcile their rate and evidence before wiring the journal to provider dispatch.
