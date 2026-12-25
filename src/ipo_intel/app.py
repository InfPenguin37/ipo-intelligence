"""Streamlit research dashboard. Start with `make run` or `ipo app`."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from ipo_intel import pipeline, tracking
from ipo_intel.store import Store
from ipo_intel.calendar import now as calendar_now
from ipo_intel.operations import financial_fields, live_subscription_fields, refresh_calendar
from ipo_intel.config import scrapers_enabled
from ipo_intel.forecast_ledger import (
    DISPLAY_COLUMNS,
    append_forecast,
    load_forecasts,
    merge_uploaded_forecasts,
)
from ipo_intel.report import DISCLAIMER
from ipo_intel.schema import ALL_KEYS, MARKET_KEYS

st.set_page_config(page_title="IPO Intelligence", page_icon="📈", layout="wide")

_MARKET_LABELS = {
    "issue_size_cr": "Issue size",
    "price_band_high": "Upper price band",
    "price_band_low": "Lower price band",
    "final_issue_price": "Final issue price",
    "structure": "Issue structure",
    "ofs_share": "Offer-for-sale share",
    "sub_overall": "Overall subscription",
    "sub_qib": "QIB subscription",
    "sub_nii": "NII subscription",
    "sub_retail": "Retail subscription",
    "listing_date": "Listing date",
}


def _format_market_value(field: str, value: object) -> str:
    if isinstance(value, (int, float)):
        if field == "issue_size_cr":
            return f"₹{value:,.2f} Cr"
        if field == "ofs_share":
            return f"{value * 100:.1f}%"
        if field.startswith("sub_"):
            return f"{value:g}×"
        if field in {"price_band_high", "price_band_low", "final_issue_price"}:
            return f"₹{value:,.2f}"
    return str(value)


def _short_verdict_class(verdict: str) -> str:
    if verdict.startswith("STRONG APPLY"):
        return "verdict-strong"
    if verdict == "APPLY":
        return "verdict-apply"
    if verdict.startswith("NEUTRAL"):
        return "verdict-neutral"
    if verdict == "AVOID":
        return "verdict-avoid"
    return "verdict-unknown"


def _live_fetch_enabled() -> bool:
    if not scrapers_enabled():
        return False
    try:
        setting = st.secrets.get("IPO_ENABLE_SCRAPERS")
    except StreamlitSecretNotFoundError:
        return True
    return setting is None or str(setting).strip() == "1"


st.markdown(
    """
    <style>
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 1440px; padding-top: 2.25rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { opacity: .76; }
    h1, h2, h3 { letter-spacing: -0.025em; }
    h1 { font-size: 2.15rem !important; }
    h2 { font-size: 1.35rem !important; margin-bottom: .35rem !important; }
    [data-testid="stMetric"] {
        border: 1px solid color-mix(in srgb, currentColor 16%, transparent);
        border-radius: 14px;
        padding: 1rem 1.05rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, .08);
    }
    [data-testid="stMetricLabel"] p { opacity: .76; font-size: .82rem; }
    [data-testid="stMetricValue"] { font-weight: 650; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: color-mix(in srgb, currentColor 16%, transparent) !important;
        border-radius: 16px;
    }
    .stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button {
        border-radius: 10px;
        font-weight: 650;
        min-height: 2.75rem;
    }
    [data-testid="stFormSubmitButton"] button p { color: inherit; }
    [data-testid="stDataFrame"], [data-testid="stAlert"] { border-radius: 12px; }
    .eyebrow {
        opacity: .76;
        font-size: .72rem;
        font-weight: 750;
        letter-spacing: .14em;
        text-transform: uppercase;
        margin-bottom: .35rem;
    }
    .lede { opacity: .76; font-size: 1rem; margin-top: -.45rem; }
    .section-note { opacity: .76; font-size: .88rem; margin: -.1rem 0 1rem; }
    .verdict {
        font-size: .78rem;
        font-weight: 750;
        letter-spacing: .08em;
        text-transform: uppercase;
        margin: 0;
        opacity: .82;
    }
    .verdict-badge {
        display: inline-block;
        border: 1px solid currentColor;
        border-radius: 999px;
        padding: .4rem .8rem;
        font-size: 1.02rem;
        font-weight: 750;
        line-height: 1.25;
    }
    .verdict-strong { border-color: #16803c; background: color-mix(in srgb, #16803c 14%, transparent); }
    .verdict-apply { border-color: #25834a; background: color-mix(in srgb, #25834a 10%, transparent); }
    .verdict-neutral { border-color: #d99a19; background: color-mix(in srgb, #d99a19 14%, transparent); }
    .verdict-avoid { border-color: #c23838; background: color-mix(in srgb, #c23838 12%, transparent); }
    .verdict-unknown { color: inherit; background: color-mix(in srgb, currentColor 8%, transparent); }
    .status {
        display: inline-block;
        background: color-mix(in srgb, currentColor 8%, transparent);
        border: 1px solid color-mix(in srgb, currentColor 24%, transparent);
        border-radius: 999px;
        font-size: .78rem;
        font-weight: 650;
        padding: .3rem .65rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

live_fetch_enabled = _live_fetch_enabled()

with st.sidebar:
    st.title("Research desk")
    st.caption("Build a listing outlook from live signals, your inputs, and the trained model.")

    with st.expander("Manual overrides", expanded=False):
        overrides_text = st.text_area(
            "One key=value per line",
            placeholder="sub_retail=2.4\nissue_size_cr=2500",
            help="Use this for subscription, issue details, or other values missing from the sources.",
        )
        st.caption("Fields: " + ", ".join(ALL_KEYS))

st.markdown('<div class="eyebrow">LISTING OUTLOOK · RESEARCH DASHBOARD</div>', unsafe_allow_html=True)
st.title("IPO Intelligence")
st.markdown(
    '<p class="lede">A clear view of listing momentum, model expectations, and the data behind them.</p>',
    unsafe_allow_html=True,
)

db = Store().con
selected_issue = None
ipo_names = []
if live_fetch_enabled:
    refresh = st.button("Refresh calendar", help="At most once every five minutes.")
    schedule = refresh_calendar(db, force=refresh)
    items = schedule["items"]
    if schedule["state"] == "unavailable":
        st.error("Mainboard calendar unavailable. Enter an IPO name manually.")
    elif schedule["state"] == "stale":
        st.warning("Calendar refresh failed. Showing the last saved schedule.")
    elif schedule["state"] == "partial":
        st.warning("Only part of the schedule could be refreshed.")
    elif not items:
        st.info("No open or upcoming mainboard IPOs in the latest schedule.")
    if schedule.get("provisional"):
        st.info("Awaiting confirmation from the full calendar. Live retrieval is paused for these names.")
        st.dataframe(pd.DataFrame([{"Provisional IPO": row["name"]} for row in schedule["provisional"]]),
                     hide_index=True, use_container_width=True)
    if schedule["error"]:
        st.caption(schedule["error"])
    if schedule.get("last_fetched_at"):
        st.caption(f"{schedule['last_fetched_source']} · Last fetched {schedule['last_fetched_at']}")
    if schedule["as_of"] and schedule["as_of"] != schedule.get("last_fetched_at"):
        st.caption(f"Last complete calendar fetch {schedule['as_of']}")
    if items:
        options = {item["issue_id"]: item for item in items}
        counts = {}
        for item in items:
            counts[item["name"]] = counts.get(item["name"], 0) + 1
        labels = {key: (item["name"] if counts[item["name"]] == 1 else
                        f"{item['name']} · {item.get('opening_date') or 'Date pending'} · {key}")
                  for key, item in options.items()}
        ipo_names = list(labels.values())
        choice = st.selectbox("IPO name", options=list(options), index=None,
                              format_func=labels.__getitem__,
                              placeholder="Search active and upcoming mainboard IPOs")
        selected_issue = options.get(choice)
        st.dataframe(pd.DataFrame([{"Mainboard IPO": i["name"], "Status": i["status"].title(),
                                    "Opens": i.get("opening_date"), "Closes": i.get("closing_date"),
                                    "Listing": i.get("listing_date")} for i in items]),
                     hide_index=True, use_container_width=True)
else:
    st.info("Live collection is disabled. Enter an IPO name manually.")

manual_name = st.text_input("Enter another IPO" if ipo_names else "IPO name", placeholder="Enter an IPO name")
if manual_name.strip():
    selected_issue = None
name = selected_issue["name"] if selected_issue else manual_name.strip()
if selected_issue:
    opening_date, closing_date, listing_date = (selected_issue.get(field) for field in
                                               ("opening_date", "closing_date", "listing_date"))
    st.subheader("IPO schedule")
    date_columns = st.columns(3)
    for column, label, value in zip(
        date_columns,
        ("Opens", "Closes", "Expected listing"),
        (opening_date, closing_date, listing_date),
        strict=True,
    ):
        formatted_date = pd.Timestamp(value).strftime("%d %b %Y") if value else "Not announced"
        column.metric(label, formatted_date)

if selected_issue:
    current_fields = live_subscription_fields(db, selected_issue["issue_id"], calendar_now())
    if current_fields:
        latest = max(info["observed_at"] for info in current_fields.values())
        st.caption(f"Subscription data last received {latest}")
        st.dataframe(pd.DataFrame([
            {"Category": _MARKET_LABELS[field], "Subscription": f"{info['value']:g}×",
             "Received": info["observed_at"], "Source": info["source"],
             "Status": "Carried forward" if info["observed_at"] < latest else "Latest"}
            for field, info in current_fields.items()
        ]), hide_index=True, use_container_width=True)

if selected_issue:
    latest_financials = financial_fields(db, selected_issue["issue_id"], calendar_now())
    if latest_financials:
        labels = {"latest_total_income_cr": "Total income", "latest_annual_pat_cr": "Annual PAT",
                  "latest_net_worth_cr": "Net worth"}
        newest = max(row["observed_at"] for row in latest_financials.values())
        with st.expander("Reported financials"):
            st.caption(f"Last field receipt {newest}")
            st.dataframe(pd.DataFrame([
                {"Field": labels[field], "Value (₹ crore)": row["value"], "Period": row["period"] or "Unknown",
                 "Basis": row["basis"] or "Unknown", "Received": row["observed_at"], "Source": row["source"],
                 "Status": "Carried forward" if row["observed_at"] < newest else "Latest"}
                for field, row in latest_financials.items()
            ]), hide_index=True, width="stretch")

with st.form("analysis_form"):
    live = st.checkbox(
        "Fetch live data",
        value=live_fetch_enabled,
        disabled=not live_fetch_enabled,
        help=(
            "Fetch available IPO overview data, plus Chittorgarh issue, subscription and financials."
        ),
    )
    submitted = st.form_submit_button("Run analysis", type="primary", use_container_width=True)

if submitted:
    if not name or not name.strip():
        st.error(
            "Select an IPO name to run an analysis."
            if ipo_names
            else "Enter an IPO name to run an analysis."
        )
        st.stop()
    try:
        overrides = pipeline.parse_overrides(overrides_text.splitlines())
    except ValueError as e:
        st.error(str(e))
        st.stop()

    with st.spinner("Collecting data and scoring..."):
        rep = pipeline.run(
            name.strip(),
            scrape=live and live_fetch_enabled,
            overrides=overrides,
            issue=selected_issue,
        )

    if rep.get("headline_gain") is not None:
        try:
            record = append_forecast(rep)
            tracking.archive(db, [record])
        except (OSError, ValueError) as error:
            st.error(f"Could not save this forecast to the prediction history: {error}")

    st.session_state["last_report"] = rep

if "last_report" in st.session_state:
    rep = st.session_state["last_report"]
    if name and rep["name"] != name:
        st.caption("Showing your previous analysis until you run the new selection.")
    for warning in rep["warnings"]:
        st.warning(warning)

    provenance = pd.DataFrame(rep["provenance"])
    observed = {row["field"]: row["value"] for row in rep["provenance"]}
    fetched_at = pd.to_datetime(provenance["fetched_at"], errors="coerce", utc=True).max() if not provenance.empty else None
    last_updated = fetched_at.strftime("%d %b %Y, %H:%M UTC") if pd.notna(fetched_at) else "No source timestamps"

    left, right = st.columns([3, 1])
    with left:
        st.markdown(f"## {escape(rep['name'])}")
        st.caption("Live and saved information is combined with seed data and user overrides.")
    with right:
        st.markdown(
            f'<div style="text-align:right"><span class="status">Updated · {escape(last_updated)}</span></div>',
            unsafe_allow_html=True,
        )

    st.subheader("Short term")
    st.markdown('<p class="section-note">Expected listing performance and the signals behind the estimate.</p>', unsafe_allow_html=True)
    if rep["missing_short_term"]:
        st.info(
            "A listing outlook needs "
            + ", ".join(rep["missing_short_term"])
            + ". Add them under Manual overrides or enable live fetching."
        )
    elif rep.get("headline_gain") is None:
        st.info(rep["ml_status"])

    if not rep["missing_short_term"]:
        if rep.get("ml"):
            with st.container(border=True):
                headline, range_col = st.columns([1, 1])
                with headline:
                    st.metric("Estimated listing gain", f"{rep['headline_gain']:+.1f}%")
                    st.caption(rep["basis"])
                with range_col:
                    if rep.get("ml"):
                        model = rep["ml"]
                        st.metric(
                            "Model uncertainty range",
                            f"{model['q10']:+.1f}% to {model['q90']:+.1f}%",
                        )
                        st.caption(
                            f"Estimated 10th–90th percentiles. "
                            f"{model['n_train']} historical IPOs in the {model['tier']} tier."
                        )

                verdict = escape(rep["short_verdict"])
                verdict_class = _short_verdict_class(rep["short_verdict"])
                st.markdown(
                    f'<div class="verdict {verdict_class}">Short-term signal</div>'
                    f'<div style="margin-top:.35rem"><span class="verdict-badge {verdict_class}">{verdict}</span></div>',
                    unsafe_allow_html=True,
                )
                st.caption("Research indicator based on estimated listing-day gain; not an investment recommendation.")

                st.divider()
        subscriptions = [
            ("sub_overall", "Overall"),
            ("sub_qib", "QIB"),
            ("sub_nii", "NII"),
            ("sub_retail", "Retail"),
        ]
        available_subscriptions = [
            (field, label, observed[field])
            for field, label in subscriptions
            if observed.get(field) is not None
        ]
        if available_subscriptions:
            st.markdown("#### Reported subscription")
            st.caption(
                "Latest available demand snapshot, not a projection. Subscription can change until bidding closes."
            )
            subscription_cols = st.columns(len(available_subscriptions))
            for column, (_, label, value) in zip(subscription_cols, available_subscriptions):
                column.metric(label, f"{value:g}×")

        market_rows = [
            {
                "Data point": _MARKET_LABELS[row["field"]],
                "Value": _format_market_value(row["field"], row["value"]),
                "Source": row["source"],
                "Snapshot time (UTC)": pd.to_datetime(row["fetched_at"], utc=True).strftime(
                    "%d %b %Y, %H:%M"
                ),
            }
            for row in rep["provenance"]
            if row["field"] in MARKET_KEYS and row["field"] in _MARKET_LABELS
        ]
        if market_rows:
            st.markdown("#### Current market data used")
            st.dataframe(pd.DataFrame(market_rows), hide_index=True, use_container_width=True)


    st.subheader("Long term")
    st.markdown('<p class="section-note">A fundamentals-based view over a 1–3 year horizon.</p>', unsafe_allow_html=True)
    long_term = rep.get("long_term")
    if long_term:
        score_col, verdict_col, coverage_col = st.columns([1, 1.7, 1])
        score = long_term["score"]
        score_col.metric("Fundamental Score", f"{score:.0f} / 100" if score is not None else "N/A")
        verdict_col.markdown("**Assessment**")
        verdict_col.write(long_term["verdict"])
        coverage_col.metric("Fundamental coverage", f"{long_term['coverage_pct']}%")
        if long_term["provisional"]:
            st.warning(
                "Provisional score only: the score is normalized over the categories with usable data. "
                "It is not a complete investment verdict."
            )
        valuation = []
        for label, key, suffix in (
            ("Blended growth", "blended_growth_pct", "%"),
            ("PEG", "peg", ""),
            ("Discount to best peer", "peer_discount_pct", "%"),
        ):
            value = long_term[key]
            if value is not None:
                valuation.append(f"{label} **{value}{suffix}**")
        if valuation:
            st.markdown(" · ".join(valuation))
        parts = pd.DataFrame(
            [{"Factor": factor.title(), "Score": score} for factor, score in long_term["parts"].items()]
        )
        if not parts.empty:
            st.dataframe(
                parts,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Score": st.column_config.ProgressColumn("Score / 10", min_value=0, max_value=10, format="%d"),
                },
            )
        for item in long_term["evidence"]:
            st.write(f"- {item}")
        for item in long_term["unusable_fields"]:
            st.caption(item)
        if long_term["missing_fields"]:
            st.caption("Still needed: " + "; ".join(long_term["missing_field_descriptions"]))
    else:
        missing = ", ".join(rep.get("long_term_missing", []))
        st.info(f"Long-term score is not available yet. Missing fundamentals: {missing}")

    with st.expander("Data sources & freshness"):
        if provenance.empty:
            st.caption("No source fields were available for this analysis.")
        else:
            details = provenance.rename(
                columns={
                    "field": "Field",
                    "value": "Value",
                    "source": "Source",
                    "fetched_at": "Retrieved (UTC)",
                }
            )
            details["Value"] = details["Value"].astype(str)
            st.dataframe(details, hide_index=True, use_container_width=True)

    st.caption(DISCLAIMER)
else:
    with st.container(border=True):
        st.markdown("### Start with an IPO")
        st.write("Choose a company in the Research desk, then run an analysis to review listing signals and fundamentals.")
        st.caption("A compatible local model is used automatically when available. You can fetch live data or enter values manually.")

st.subheader("Listing-open performance")
st.caption("Scheduled final-subscription forecasts · NSE opening price, or BSE for BSE-only listings.")
# Each input can change a cohort even when no new forecast or outcome was written.
revision = tracking.performance_revision(db)
cache_key = (str(db.execute("PRAGMA database_list").fetchone()[2]), revision)
if st.session_state.get("performance_revision") != cache_key:
    st.session_state["performance"] = tracking.evaluate(db)
    st.session_state["performance_revision"] = cache_key
performance = st.session_state["performance"]
if not performance["records"]:
    st.info("No scheduled final-subscription forecasts yet.")
for result in performance["summary"]:
    if result["n"]:
        st.write(f"{result['tier'].title()} · {result['artifact'][:12]} · "
                 f"{result['n']} verified · MAE {result['mae']:.2f} pp · "
                 f"Direction accuracy {result['direction_accuracy']:.1%}")
if performance["records"]:
    frame = pd.DataFrame(performance["records"]).rename(columns={
        "predicted": "Predicted %", "actual": "Opening gain %", "absolute_error": "Absolute error (pp)",
        "direction": "Direction correct", "status": "Verification", "predicted_at": "Forecast UTC",
    })
    st.dataframe(frame, hide_index=True, use_container_width=True)
db.close()

st.subheader("Prediction history")
st.caption(
    "Personal and legacy analyses are excluded from scheduled performance. "
    "Use final_issue_price, exchanges, listing_open_exchange and actual_listing_open_price "
    "when updating the CSV. Keep a backup of your history."
)
history = load_forecasts()
display_columns = [column for column in DISPLAY_COLUMNS if column in history]
if history.empty:
    st.info("No forecasts recorded yet.")
else:
    st.dataframe(
        history[display_columns],
        hide_index=True,
        use_container_width=True,
        column_config={
            "predicted_open_gain_pct": st.column_config.NumberColumn("Predicted open gain", format="%+.1f%%"),
            "ml_q10": st.column_config.NumberColumn("ML 10th percentile", format="%+.1f%%"),
            "ml_q50": st.column_config.NumberColumn("ML median", format="%+.1f%%"),
            "ml_q90": st.column_config.NumberColumn("ML 90th percentile", format="%+.1f%%"),
            "actual_listing_open_gain_pct": st.column_config.NumberColumn("Actual open gain", format="%+.1f%%"),
            "actual_listing_close_gain_pct": st.column_config.NumberColumn("Actual close gain", format="%+.1f%%"),
        },
    )
st.download_button(
    "Download prediction history CSV",
    data=history.to_csv(index=False).encode("utf-8"),
    file_name="ipo_forecast_history.csv",
    mime="text/csv",
)

with st.form("forecast_outcome_import_form"):
    uploaded_ledger = st.file_uploader("Upload an updated prediction history CSV", type="csv")
    import_submitted = st.form_submit_button("Import and update history")

if import_submitted:
    if uploaded_ledger is None:
        st.error("Choose an updated prediction history CSV to import.")
    else:
        try:
            imported = pd.read_csv(uploaded_ledger)
            updated_history = merge_uploaded_forecasts(imported)
        except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as error:
            st.error(f"Could not import prediction history: {error}")
        except OSError as error:
            st.error(f"Could not save the updated prediction history: {error}")
        else:
            st.success(f"Prediction history updated with {len(updated_history)} forecast rows.")
            st.rerun()
