# IPO Intelligence · Phase 5A design review

**31 December 2026 · Approved by Joy.** The design and screenshot revision is `8a639793f8b48caca5c6b5ad4704abe771794903` on local branch `phase-5a-prototype`. A8 adds only review documentation. PR #7 merge `56a50a1` is the base. The entire [review gallery](05A-evidence/README.md) sits outside the served directory.

## Open the prototype

Open [index.html](../../design/phase-5/index.html) in Chrome, keeping the adjacent files in place. From the repository root on macOS run `open -a "Google Chrome" design/phase-5/index.html`. No server or installation is needed for this route. Narrow the window or use the responsive device toolbar to inspect the phone layout.

For reproducible links, use the existing Conda environment and run the following command from the repository root. Stop it with Control-C.

```sh
python -m http.server 4172 --bind 127.0.0.1 --directory design/phase-5
```

## Two-minute walkthrough

1. **0–25 seconds.** Start on [Home](http://127.0.0.1:4172/#home). Find the two offers closing today. Open Aruna Grid Systems, expand its sources and compare the income and profit periods.
2. **25–50 seconds.** Return to [Open IPOs](http://127.0.0.1:4172/#open). Sort by issue size, inspect [Aakar Ceramics](http://127.0.0.1:4172/#issue/aakar) and look for carried retail demand, zero QIB and missing overall demand. Back should restore the list.
3. **50–85 seconds.** Open [Listing results](http://127.0.0.1:4172/#results). Compare Pavan and Suri. [Pavan](http://127.0.0.1:4172/#issue/pavan) opened at ₹120 on NSE against a final price of ₹98. Follow the calculation to the benchmark rule. [Suri](http://127.0.0.1:4172/#issue/suri) still needs the NSE opening price.
4. **85–105 seconds.** Use the scenario control in the preview strip on Pavan to select [Corrected result](http://127.0.0.1:4172/#issue/pavan?mode=corrected). Only the new +₹23.00 and +23.47% remain. Check the forecast explanation and the separate accuracy area below listing history.
5. **105–120 seconds.** Compare [No open IPOs](http://127.0.0.1:4172/#home?mode=empty), [Delayed update](http://127.0.0.1:4172/#home?mode=stale) and [Offline](http://127.0.0.1:4172/#home?mode=offline). Restore the busy day. These controls simulate publications locally.

Additional examples include [partial coverage](http://127.0.0.1:4172/#home?mode=partial), [a failed attempt](http://127.0.0.1:4172/#home?mode=failed), [a renamed offer](http://127.0.0.1:4172/#issue/neel?mode=amended), [a very long name](http://127.0.0.1:4172/#issue/aruna?mode=long), [an undefined percentage](http://127.0.0.1:4172/#issue/aero), [a flat opening](http://127.0.0.1:4172/#issue/maya), [a hidden field](http://127.0.0.1:4172/#issue/aakar?mode=withheld) and [interrupted loading](http://127.0.0.1:4172/#issue/aruna?mode=loading).

## Decisions in this design

- One layout system. The desktop table becomes labelled rows on phones. Open mainboard IPOs lead. Next openings and recent gains follow. Filters affect the history only. The overall summary remains tied to the entire fictional publication.
- The original mark consists of three rising blue forms. A Georgia wordmark anchors the system sans-serif interface. Initials come from the example names. No company branding or third-party assets are used.
- The review clock is 10 April 2026 at 11:00 IST. Data cutoff is 10:55, publication 10:57 and activation 10:58. Calendar and field observations retain their own times. The stale example moves the reader to 14 April. The sample has six open offers, four upcoming, five exceptions, 24 verified outcomes and six due pending. Only 23 percentages are defined.
- [Inventory and annotated layouts](05A-design.md) · [Component sheet](../../design/phase-5/sheet.html) · [Seven walkthroughs and corrections](05A-design.md#a6--developer-walkthrough)

## Visual tokens and checks

Page #F7F8FA, white surfaces, rule #DEE4EC, blue wash #EDF3FC and 14 px group radius. Body 1 rem at 1.48, supporting text 0.875 rem, heading 1.75–2.25 rem with a 1.6 rem narrow variant. Tabular figures, 1160 px content cap and 16/24/32 px gutters. Minimum 44 px control height. Focus uses 3 px and a 3 px offset.

| Colour | Tested background | Contrast |
| --- | --- | --- |
| Ink #142236 | #F7F8FA | 15.06 to 1 |
| Secondary #4B5C70 | #F7F8FA | 6.45 to 1 |
| Link #174EA6 | #EAF0F9 | 6.85 to 1 |
| Attention #805000 | #FFF4DB | 6.27 to 1 |
| Loss #AB2936 | White | 6.77 to 1 |
| Gain #12643B | #F1F6FF | 6.65 to 1 |
| Focus #185DC8 | #EAF0F9 | 5.33 to 1 |
| Preview #354F75 | #EAF0F9 | 7.25 to 1 |

## Reproduction and evidence

With the loopback server running, use the existing Node and Chrome. The driver launches a temporary Chrome profile, intercepts non-loopback requests, checks for page exceptions and closes the browser. Set CHROME to the executable path if different. Generate screenshots to a temporary directory to preserve the tracked review set.

```sh
node design/checks/phase5.mjs
node design/checks/phase5.mjs layouts
node design/checks/phase5.mjs gallery "$(mktemp -d)"
```

- Chrome 159.0.8154.113 on macOS 27.0.1 arm64, Node 24.24.0. Seven scripted journeys passed. The same journeys passed opening the local file with no network. The review server was stopped.
- Layout verification passed 110 combinations across 11 routes or scenarios. Widths included 320, 390, 768, 844 landscape, 1024, 1060, 1152 and 1440 CSS pixels. Additional passes doubled root text size at 390 and 1440. Tested keyboard menu entry, Escape and focus return, Tab, visible focus, disclosure, search, reduced-motion preference and cancellation of the delayed view.
- Thirty captures include the seven core views at 390 × 844 and 1440 × 900, full-page variants and narrower or exceptional states. Reviewed screenshots for hierarchy and clarity. The first visual and width passes found wrapped navigation, hidden menu artwork, compressed demand and result fields and overflow at enlarged text size. Fixed the selector collisions and compact cell widths, adapted navigation to available space, clarified stale dates and returned pending detail links to Results. Repeated the browser checks and regenerated the gallery.
- The three browser runs recorded 73, 562 and 151 loopback requests respectively. No external network requests or script exceptions. These are multiple full navigations for test coverage, not production traffic estimates.
- On `8a63979`, [C0](05C-verification.md#c0--reproduce-from-a-known-revision) with Conda ipo-intel Python 3.12.15, a new temporary home and copied seed passed 217 CLI and tracking tests in 11.89 s, 236 Phase 4 tests in 28.65 s and the full 848 in 61.49 s. Overlapping selections are not additive. The strict Phase 3B guard reported zero open criteria. The branch diff from `56a50a1` contains only design files, browser checks and roadmap evidence.

## Limits and follow-up

These checks use developer-operated Chrome with emulated viewports and enlarged text. They do not establish real user comprehension, physical device or Safari behavior, screen reader compatibility or complete accessibility conformance. A later functional build needs those checks. The busy-day history and aggregate numbers are simulated from local examples. Reader time is pinned. Changing the selector replaces the example. There is no live clock, provider access, production schema reader, data synchronization, permission enforcement test, load test or hosting claim. The conditions illustrated for S13–S20 do not satisfy the 5B–5C integration requirements.

No known blocking design defect remains from the walkthrough. The production site must remain independent of this study. Do not ship the sample records or toolbar. Leave 3D.2, external gates, real publication and ML deferred.

## Design decision

**A16 accepted · 31 December 2026.** Joy approved `8a63979` for the phone and desktop experience, including the IPO Intelligence name, open-first hierarchy, navigation, issuer detail, listing results and unavailable forecast and accuracy sections. The geometric mark beside the name is provisional. Keep it for now and revisit it later without delaying the functional preview. The name should remain readable and accessible on its own if the mark changes. No redesign was requested.

The reviewed prototype and screenshots remain unchanged. The [functional website](05B-website.md) has a separate tooling decision. This approval does not cover installation, integrated verification or release.
