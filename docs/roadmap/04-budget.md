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

## Corrected H21 and H24 accounting

Identify each resource window by its UTC start and reset in microsecond precision. Reject an older meter or overlapping replacement window. Reserve all required resources in one immediate SQLite transaction. Each attempt gets a new ticket. Only a prepared ticket with known non-dispatch can be cancelled. Dispatching, uncertain and consumed attempts count throughout the window. A stopped worker does not release resources. Successful unchanged artifacts bypass dispatch. The offline journal assumes the supplied base excludes locally accounted work. Direct local CLI file operations have no provider costs. A future dispatcher needs actual meters and enforced free limits.

| Profile | Build minutes if one rounded minute each | Modeled high-activity day bytes | Static requests exercised | Clients |
|---|---:|---:|---:|---:|
| Normal | 243 | 39,433,216 | 10 | 10 |
| Busy | 347 | 359,161,856 | 25 | 25 |
| Stress | 460 | 2,964,586,496 | 250 | 25 |
| Viral | 460 | 49,658,986,496 | 1,000 | 50 |

The day model distributes page visits and bots evenly, adds a full bidding day of publications, all issuer updates and important backups, and one restore. Bursts can exceed it. The monthly scenarios above remain estimates. See [observed sizes and timing](04-corrections-review.md) for the separate synchronized adapter test.

Storage includes the indexed database, sampled planning WAL allowance, nine retained copies, one staging and one recovery copy growing with the database, and three publication-sized slots. Include extra space for manifests, private companions, failures and retained diagnostic material on a real host. With a hypothetical 210,000,000-byte deployment and 1 MiB retained monthly growth, the worksheet yields 229,322,056 / 254,487,880 / 292,236,616 / 367,734,088 / 518,729,032 bytes at 1/3/6/12/24 months. The measured historical 663 MiB full Conda installation adds about 485 MB to each of those figures. The smaller deployment has never been verified. A host cannot qualify on these projections alone.
