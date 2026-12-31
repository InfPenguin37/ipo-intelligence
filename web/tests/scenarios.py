"""Handcrafted fictional publications for the static reader. Output to test harness only."""
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import sys

from ipo_intel.observation_time import calendar_status
from ipo_intel.publication import (cutoff, decode, digest, encode, pending_reason, semantic,
                                   summarize, validate)
from ipo_intel.publication_io import inspect

FIXTURES = Path(__file__).resolve().parents[2] / "tests/fixtures/hosting"
BASE = decode((FIXTURES / "publication-v2.json").read_bytes())
NOW = "2026-04-10T11:00:00+05:30"
AS_OF = "2026-04-10T10:55:00+05:30"
EARLY = "2026-04-10T10:00:00+05:30"
LATER = "2026-04-10T10:30:00+05:30"
FULL = "2026-04-10T07:05:00+05:30"
DAY = date(2026, 4, 10)
MISSING = dict(availability="missing", source=None, observed_at=None, value=None, carried=False)


def apr(n):
    return f"2026-04-{n:02}" if n else None


def row(num, name, start, end, listing, state=None):
    i = deepcopy(BASE["issues"][0])
    i.update(issue_id=f"fictional:{num}", name=name, opening_date=start, closing_date=end,
             listing_date=listing, milestones=[], schedule=None)
    i["status"] = state or calendar_status(i, cutoff(AS_OF))
    if state:
        i["calendar_receipts"]["source_status"] = i["calendar_receipts"]["name"]
    for field in i["subscriptions"].values():
        field.update(MISSING)
    return i


def result(i, price=None, opening=None, venue="NSE"):
    o = i["outcome"]
    receipts = o["field_receipts"]
    if venue != "NSE":
        i["exchanges"] = ["BSE"]
    o.update(final_issue_price=price, listing_open_price=opening, listing_open_exchange=venue,
             listing_date=i["listing_date"])
    for key in ("final_issue_price", "listing_open_price"):
        if o[key] is None:
            del receipts[key]
        else:
            receipts[key].update(value=o[key])
    if price is None or opening is None:
        reason = pending_reason(cutoff(AS_OF), i["listing_date"], venue, opening, price, "outcome_pending")
        o.update(status="outcome_pending", reason=reason, revision=None, verified_at=None,
                 listing_open_gain_rupees=None, listing_open_gain_pct=None)
    else:
        o.update(listing_open_gain_rupees=opening - price, reason=None if price else "undefined_percentage",
                 listing_open_gain_pct=(opening - price) / price * 100 if price else None,
                 revision=digest(encode(receipts)))
    for key in list(i["calendar_receipts"]):
        if key in i and i[key] is None:
            del i["calendar_receipts"][key]
    return i


def busy(mode):
    offers = [
        ("Aruna Grid Systems", 8, 10, 15, 324, 342, 1240, [8.42, 6.18, 12.45, 7.32]),
        ("Prism Harbour Logistics", 8, 10, 15, 185, 195, 685.5, [3.76, 4.2, 2.14, 5.05]),
        ("Kaveri Precision Tools", 9, 13, 16, 412, 435, 862, [2.18, 2.75, 1.94, 1.38]),
        ("Tulya Health Sciences", 9, 13, 16, 248, 261, 1520, [1.35, 1.86, 1.22, 0]),
        ("Meridian Fibreworks", 10, 14, 17, 96, 102, 430, [.64, .97, .12, .68]),
        ("Aakar Ceramics", 10, 14, 17, 72, None, 305, [None, 5, 12 if mode == "earlier" else 0, -1]),
        ("Neelora Mobility", 13, 15, 20, 260, 274, 980, []),
        ("Vanya Agro Foods", 14, 16, 21, 142, 150, 560, []),
        ("Oriel Water Technologies", 16, 20, 23, 385, 405, 2100, []),
        ("Indus Valley Textiles", 24, 28, None, None, 318, None, []),
    ]
    for num, (name, start, end, listing, low, high, size, demand) in enumerate(offers, 1):
        if num == 7 and mode in ("amended", "moved"):
            name, start, end, listing = name + " India", 16, 20, 23
        if num == 1 and mode == "long":
            name = "Fictional" + "x" * 141
        i = row(num, name, apr(start), apr(end), apr(listing))
        if mode == "moved" and num == 8:
            i["name"] = "Neelora Mobility India"
        if mode == "large" and num == 1:
            size = 1234567.89
        i.update(price_band_low=low, price_band_high=high, issue_size_cr=size)
        if demand:
            sessions = [dict(opens_at=None if num == 5 else apr(d) + "T10:00:00+05:30",
                             closes_at=apr(d) + "T17:00:00+05:30") for d in range(start, end + 1)]
            i["schedule"] = dict(sessions=sessions, source="Fictional calendar", observed_at=FULL)
        for k, val in zip(("sub_overall", "sub_retail", "sub_qib", "sub_nii"), demand):
            if val is None:
                continue
            carried = num == 6 and k == "sub_retail"
            i["subscriptions"][k].update(value=val, availability="available", source="Fictional exchange",
                                         carried=carried, observed_at=EARLY if carried else LATER)
        if num == 6:
            if mode == "returned":
                i["subscriptions"]["sub_qib"].update(value=12, observed_at=AS_OF)
            if mode == "withheld":
                i["subscriptions"]["sub_qib"].update(MISSING, availability="rights_withheld")
            i["financials"]["latest_annual_pat_cr"].update(value=-3.5, period="FY2025")
            i["financials"]["latest_net_worth_cr"].update(unit=None, basis=None, period=None)
            i["data_quality"] = ["financial_statement_incomplete"]
        yield result(i)
    for n, (name, state) in enumerate([("Sola Irrigation", None), ("Sola Irrigation", "postponed"),
                                       ("Riverhill Castings", "suspended"), ("Niva Paper Mills", "withdrawn")], 11):
        yield result(row(n, name, None, None, apr(9) if state else None, state))
    yield result(row(15, "Bhumi Cooling", apr(6), apr(8), apr(13)))
    yield result(row(16, "Summit Mills", apr(6), apr(8), apr(10)), 98)
    yield result(row(17, "Dune Paper", apr(6), apr(8), apr(10)), opening=112)
    yield result(row(18, "Sandstone", apr(6), apr(8), apr(10)), 80, venue=None)
    for n in range(25):
        name, price, opening = [
            ("Pavan Solar Systems", 98, 121 if mode == "corrected" else 120),
            ("Tara Alloy Works", 100, 94), ("Maya Learning", 100, 100), ("Aerova Bearings", 0, 10),
        ][n] if n < 4 else (f"Sample Industries {n}", 100, 100 + n % 5 - 2)
        listed = DAY - timedelta(days=n)
        i = row(20 + n, name, (listed - timedelta(days=4)).isoformat(),
                (listed - timedelta(days=1)).isoformat(), listed.isoformat(), "listed")
        if n == 0:
            i["visible"] = False
            sessions = [dict(opens_at=apr(d) + "T10:00:00+05:30", closes_at=apr(d) + "T17:00:00+05:30")
                        for d in range(6, 10)]
            i["schedule"] = dict(sessions=sessions, source="Fictional calendar", observed_at=BASE["freshness"]["calendar_full_at"])
            for event, roles in [(sessions[0]["opens_at"], ["opening"]), (sessions[0]["closes_at"], ["daily_close"]),
                                 (sessions[-1]["closes_at"], ["daily_close", "final"])]:
                field = dict(value=7, unit="multiple", source="Fictional exchange", availability="available",
                             carried=False, published_at=event, observed_at=event, ingested_at=LATER)
                i["milestones"].append(dict(event_at=event, roles=roles, fields=dict(sub_retail=field)))
            if mode in ("pending", "dual-pending"):
                opening = None
            if mode == "nse":
                i["exchanges"] = ["NSE"]
                price, opening = 5, -1
                i["milestones"].pop()
        if mode == "fractional" and n < 2:
            price, opening = [(98, 98.004), (100.012, 99.999)][n]
        yield result(i, price, opening, "BSE" if n == 1 else "NSE")


def scenario(mode):
    doc = deepcopy(BASE)
    doc.update(as_of=AS_OF, published_at="2026-04-10T10:57:00+05:30", activated_at="2026-04-10T10:58:00+05:30")
    if mode in ("reactivated", "corrected", "pending", "removed", "withheld", "amended", "moved", "returned"):
        doc["activated_at"] = "2026-04-10T10:59:00+05:30"
    doc["freshness"] = dict(calendar_full_at=FULL, calendar_attempt_at=FULL, calendar_attempt_result="complete")
    if mode == "outage":
        doc["activated_at"] = NOW
    if mode in ("partial", "failed", "outage"):
        doc["freshness"].update(calendar_attempt_result="partial" if mode == "partial" else "failed",
                                calendar_attempt_at=EARLY,
                                calendar_full_at=FULL.replace("-10T", "-09T") if mode == "partial" else FULL)
    issues = sorted(busy(mode), key=lambda i: i["issue_id"])
    if mode == "minute":
        doc["next_refresh_at"] = "2026-04-10T11:30+05:30"
    if mode == "threshold":
        doc.update(as_of=LATER, published_at=LATER, activated_at=LATER)
    if mode == "summary":
        issues = [i for i in issues if int(i["issue_id"].split(":")[1]) in (7, 16, 17, 20, 21, 22, 23)]
    if mode == "rollback":
        doc.update(activated_at=NOW, as_of="2026-04-10T10:54:00+05:30")
    if mode == "none":
        issues = []
    if mode == "empty":
        issues = [i for i in issues if i["status"] == "upcoming"]
    if mode == "removed":
        issues = [i for i in issues if i["issue_id"] != "fictional:6"]
    if mode == "year-end":
        # Keep one approved result. A due unresolved issue stays due across the rollover.
        issues = [i for i in issues if i["issue_id"] in ("fictional:16", "fictional:20")]
        issues[0]["outcome"]["listing_date"] = issues[0]["listing_date"] = "2026-12-31"
        final = "2026-12-31T23:59:00+05:30"
        doc.update(as_of=final, published_at=final, activated_at=final)
        for key in ("calendar_full_at", "calendar_attempt_at"):
            doc["freshness"][key] = "2026-12-31T07:05:00+05:30"
    doc.update(issues=issues, results=summarize(issues, cutoff(doc["as_of"])))
    doc["revision_id"] = digest(encode(semantic(doc)))
    return validate(doc)


if __name__ == "__main__":
    doc = scenario(sys.argv[1])
    at = cutoff(sys.argv[2] if len(sys.argv) > 2 else NOW)
    # The oracle is built before JavaScript receives any bytes. Keep the original
    # serialized value separate so the UI cannot validate its own expectations.
    truth = dict(results=doc["results"], names={i["issue_id"]: i["name"] for i in doc["issues"]},
                 prices={i["issue_id"]: [i["outcome"][k] for k in
                         ("listing_open_exchange", "final_issue_price", "listing_open_price",
                          "listing_open_gain_rupees", "listing_open_gain_pct")] for i in doc["issues"]})
    sys.stdout.buffer.write(encode(dict(raw=encode(doc).decode(), inspector=inspect(doc, at), truth=truth)))
