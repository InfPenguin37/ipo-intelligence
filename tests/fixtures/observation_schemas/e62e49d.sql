-- Original store and operations schemas from e62e49d.
CREATE TABLE IF NOT EXISTS snapshots (ipo TEXT, ts TEXT, payload TEXT);
CREATE TABLE IF NOT EXISTS history (
  name TEXT PRIMARY KEY, listing_date TEXT, issue_size_cr REAL, price_band_high REAL, ofs_share REAL,
  sub_overall REAL, sub_qib REAL, sub_nii REAL, sub_retail REAL, listing_gain_pct REAL,
  listing_open_price REAL, listing_close_price REAL, listing_open_gain_pct REAL,
  listing_close_gain_pct REAL, listing_gain_basis TEXT, day1_close_pct REAL, source TEXT
);
CREATE TABLE IF NOT EXISTS ipos (
    id TEXT PRIMARY KEY, data TEXT NOT NULL, observed_at TEXT NOT NULL, active INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS refresh_log (
    id INTEGER PRIMARY KEY, job TEXT, issue_id TEXT, attempted_at TEXT, source TEXT,
    success INTEGER, message TEXT
);
CREATE INDEX IF NOT EXISTS refresh_by_job ON refresh_log(job, issue_id, id);
CREATE TABLE IF NOT EXISTS financial_snapshots (
    issue_id TEXT REFERENCES ipos(id), observed_at TEXT, source TEXT, data TEXT,
    PRIMARY KEY(issue_id, observed_at)
);
CREATE TABLE IF NOT EXISTS subscription_snapshots (
    issue_id TEXT REFERENCES ipos(id), window TEXT, observed_at TEXT, source TEXT,
    data TEXT, confirmation TEXT, PRIMARY KEY(issue_id, window)
);
CREATE TABLE IF NOT EXISTS subscription_observation_revisions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    window TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    source TEXT NOT NULL,
    data TEXT NOT NULL,
    invalid_fields TEXT NOT NULL,
    PRIMARY KEY(issue_id, window, observed_at, source)
);
CREATE TABLE IF NOT EXISTS predictions (
    forecast_id TEXT PRIMARY KEY, issue_id TEXT REFERENCES ipos(id), origin TEXT NOT NULL,
    forecasted_at TEXT, checkpoint TEXT, model_version TEXT, artifact_id TEXT,
    tier TEXT, payload TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS official_checkpoint
    ON predictions(issue_id, checkpoint, artifact_id) WHERE origin='scheduled';
CREATE TRIGGER IF NOT EXISTS protect_predictions BEFORE UPDATE ON predictions
BEGIN SELECT RAISE(ABORT, 'Forecast evidence is immutable'); END;
CREATE TABLE IF NOT EXISTS forecast_opportunities (
    issue_id TEXT, checkpoint TEXT, artifact_id TEXT, tier TEXT, listing_date TEXT,
    PRIMARY KEY(issue_id, checkpoint, artifact_id)
);
CREATE TABLE IF NOT EXISTS listing_outcomes (
    revision INTEGER PRIMARY KEY, issue_id TEXT REFERENCES ipos(id), verified_at TEXT,
    listing_date TEXT, source TEXT, evidence TEXT, listing_open_exchange TEXT,
    final_issue_price REAL, listing_open_price REAL, listing_open_gain_rupees REAL,
    listing_open_gain_pct REAL
);
CREATE INDEX IF NOT EXISTS latest_outcome ON listing_outcomes(issue_id, revision);
CREATE TABLE IF NOT EXISTS collection_evidence (
    id INTEGER PRIMARY KEY,
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    kind TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE(issue_id, kind, payload)
);
CREATE INDEX IF NOT EXISTS collection_evidence_by_issue ON collection_evidence(issue_id, kind, id);
CREATE TABLE IF NOT EXISTS collection_decisions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    checkpoint TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(issue_id, checkpoint)
);
CREATE TABLE IF NOT EXISTS checkpoint_decision_revisions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    checkpoint TEXT NOT NULL,
    event_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(issue_id, checkpoint, event_at)
);
CREATE TABLE IF NOT EXISTS observation_expectations (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    job TEXT NOT NULL,
    window_key TEXT NOT NULL,
    schedule_key TEXT NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    first_known_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    basis TEXT NOT NULL,
    PRIMARY KEY(issue_id, job, window_key, schedule_key)
);
CREATE TABLE IF NOT EXISTS expectation_supersessions (
    issue_id TEXT NOT NULL,
    job TEXT NOT NULL,
    window_key TEXT NOT NULL,
    schedule_key TEXT NOT NULL,
    ended_at TEXT NOT NULL,
    PRIMARY KEY(issue_id, job, window_key, schedule_key)
);
CREATE TABLE IF NOT EXISTS opportunity_transitions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    effective_at TEXT NOT NULL,
    job TEXT NOT NULL,
    event_at TEXT NOT NULL,
    prior_revision TEXT NOT NULL,
    replacement_revision TEXT,
    reason TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    PRIMARY KEY(issue_id, effective_at, job, event_at, prior_revision, reason)
);
CREATE TABLE IF NOT EXISTS issue_identity_review (
    issue_id TEXT PRIMARY KEY REFERENCES ipos(id),
    candidates TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identity_resolutions (
    alias TEXT PRIMARY KEY,
    canonical_id TEXT NOT NULL REFERENCES ipos(id),
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identity_resolution_overrides (
    alias TEXT PRIMARY KEY REFERENCES ipos(id),
    canonical_id TEXT NOT NULL REFERENCES ipos(id),
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identity_review_timestamps (
    candidate TEXT PRIMARY KEY REFERENCES ipos(id),
    recorded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_observations (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    observed_at TEXT NOT NULL,
    source TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY(issue_id, observed_at, data)
);
CREATE TABLE IF NOT EXISTS calendar_observation_authority (
    issue_id TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    data TEXT NOT NULL,
    classification TEXT NOT NULL CHECK(classification IN ('accepted','partial','settled')),
    PRIMARY KEY(issue_id, observed_at, data),
    FOREIGN KEY(issue_id, observed_at, data) REFERENCES calendar_observations(issue_id, observed_at, data)
);
