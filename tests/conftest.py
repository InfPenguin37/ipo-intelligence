import numpy as np
import pandas as pd
import pytest

from ipo_intel import config


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    """Every test gets its own empty data directory."""
    d = tmp_path / "data"
    monkeypatch.setattr(config, "DATA", d)
    monkeypatch.setattr(config, "DB_PATH", d / "ipo.db")
    monkeypatch.setattr(config, "RAW_DIR", d / "raw")
    monkeypatch.setattr(config, "MANUAL_DIR", d / "manual")
    monkeypatch.setattr(config, "MODELS_DIR", d / "models")
    monkeypatch.setattr(config, "FORECAST_LEDGER_PATH", tmp_path / "ledger.csv")
    return d


def make_history(n_small=150, n_large=12, seed=0) -> pd.DataFrame:
    """SYNTHETIC IPO history with a known structure, for testing mechanics only (not real data)."""
    rng = np.random.default_rng(seed)

    def rows(n, size_lo, size_hi):
        price = rng.uniform(100, 1500, n)
        return pd.DataFrame(
            {
                "issue_size_cr": rng.uniform(size_lo, size_hi, n),
                "price_band_high": price,
                "ofs_share": rng.uniform(0, 1, n),
                "sub_overall": rng.uniform(1, 80, n),
                "sub_qib": rng.uniform(1, 120, n),
                "sub_nii": rng.uniform(1, 60, n),
                "sub_retail": rng.uniform(0.5, 30, n),
            }
        )

    small = rows(n_small, 200, 4000)
    small["listing_gain_pct"] = 9 * np.log1p(small["sub_retail"]) - 15 + rng.normal(0, 4, n_small)
    small["listing_open_gain_pct"] = small["listing_gain_pct"]
    large = rows(n_large, 5000, 30000)
    large["sub_retail"] = rng.uniform(0.5, 5, n_large)
    large["listing_gain_pct"] = 8 * np.log1p(large['sub_retail']) - 5 + rng.normal(0, 2, n_large)
    large["listing_open_gain_pct"] = large["listing_gain_pct"]
    df = pd.concat([small, large], ignore_index=True)
    df["name"] = [f"IPO {i}" for i in range(len(df))]
    df["listing_date"] = pd.date_range("2022-01-01", periods=len(df), freq="5D").astype(str)
    df["source"] = "synthetic"
    df["final_issue_price"] = df["price_band_high"]
    df["listing_open_price"] = df.final_issue_price * (1 + df.listing_open_gain_pct / 100)
    df["listing_open_exchange"] = "NSE"
    df["exchanges"] = "NSE, BSE"
    df["outcome_source"] = "synthetic"
    df["outcome_verified_at"] = df.listing_date
    return df.sample(frac=1, random_state=1).reset_index(drop=True)
