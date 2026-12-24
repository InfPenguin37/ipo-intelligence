"""Plain-text report for the CLI."""
from __future__ import annotations

DISCLAIMER = "Model output for research only, not investment advice."


def to_text(rep: dict) -> str:
    L = [f"== {rep['name']} =="]
    for w in rep["warnings"]:
        L.append(f"! {w}")

    L.append("\nSHORT TERM (listing open)")
    if rep["missing_short_term"]:
        L.append(f"  Cannot estimate yet. Missing: {', '.join(rep['missing_short_term'])}")
        L.append("  Provide them with --set key=value (e.g. --set issue_size_cr=2500).")
    elif rep.get("ml"):
        m = rep["ml"]
        L.append(
            f"  Listing-open estimate ({m['tier']}): {m['q50']:+.1f}% "
            f"(q10 to q90: {m['q10']:+.1f}% to {m['q90']:+.1f}%)"
        )
        L.append(f"  {rep['basis']}  ->  {rep['short_verdict']}")
    else:
        L.append(f"  {rep['ml_status']}")

    L.append("\nLONG TERM (1-3 years)")
    lt = rep.get("long_term")
    if lt:
        score = f"{lt['score']:.0f}/100" if lt["score"] is not None else "N/A"
        L.append(f"  Score {score}  ->  {lt['verdict']}")
        L.append(f"  Fundamental coverage: {lt['coverage_pct']}%")
        for k, val in lt["parts"].items():
            L.append(f"    {k:<28} {val}/10")
        for item in lt["evidence"]:
            L.append(f"  Evidence: {item}")
        for item in lt["unusable_fields"]:
            L.append(f"  Not usable: {item}")
        if lt["missing_fields"]:
            L.append(f"  Still needed: {'; '.join(lt['missing_field_descriptions'])}")
    else:
        L.append(f"  Not scored. Missing: {', '.join(rep.get('long_term_missing', []))}")

    L.append("\nDATA USED (field, value, source, fetched at)")
    for r in rep["provenance"]:
        L.append(f"  {r['field']:<36} {str(r['value']):<12} {r['source']}  [{r['fetched_at']}]")
    L.append(f"\n{DISCLAIMER}")
    return "\n".join(L)
