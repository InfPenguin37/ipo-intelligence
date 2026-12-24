"""Collect IPOWatch issue-overview fundamentals."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

import pandas as pd
from bs4 import BeautifulSoup

from .. import config
from . import tables as T
from .base import FetchError, Fetcher
from .http import PoliteSession


def find_ipowatch_overview_url(html: str, ipo_name: str) -> str | None:
    for link in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        href = link["href"]
        url = urljoin(config.URLS["ipowatch"], href)
        parsed = urlsplit(url)
        if (parsed.scheme, parsed.netloc) != ("https", urlsplit(config.URLS["ipowatch"]).netloc):
            continue
        path = parsed.path.lower().rstrip("/")
        label = link.get_text(" ", strip=True)
        if path.endswith(("-ipo", "-ipo-details")) and T.name_matches(ipo_name, label):
            return url
    return None


def parse_ipowatch_overview(tables: list[pd.DataFrame], html: str) -> dict:
    out: dict = {}
    for table in tables:
        if table.shape[1] < 2:
            continue
        columns = {column: T.norm(column) for column in table.columns}
        purpose_column = next(
            (
                column
                for column, label in columns.items()
                if label in {"purpose", "issue objects", "objects of the issue"}
            ),
            None,
        )
        amount_column = next(
            (
                column
                for column, label in columns.items()
                if label == "crores" or "amount" in label or "amt" in label
            ),
            None,
        )
        rows = table
        if purpose_column is None or amount_column is None:
            header_index = next(
                (
                    index
                    for index, row in table.iterrows()
                    if T.norm(row.iloc[0]) in {"purpose", "issue objects", "objects of the issue"}
                    and (
                        T.norm(row.iloc[1]) == "crores"
                        or "amount" in T.norm(row.iloc[1])
                        or "amt" in T.norm(row.iloc[1])
                    )
                ),
                None,
            )
            if header_index is None:
                continue
            purpose_column, amount_column = table.columns[:2]
            rows = table.iloc[header_index + 1 :]
        repayments = [
            T.to_num(row[amount_column])
            for _, row in rows.iterrows()
            if "repayment" in T.norm(row[purpose_column])
        ]
        values = [value for value in repayments if value is not None]
        if values:
            out["ipowatch_debt_repayment_cr"] = sum(values)
            break

    text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    peer_section = re.search(
        r"peer group comparison(.{0,500}?)(?:ipo lead managers|company address)",
        text,
        re.I,
    )
    if peer_section and re.search(r"no listed companies", peer_section.group(1), re.I):
        out["ipowatch_no_listed_peers"] = 1.0
    return out


class IPOWatchFetcher(Fetcher):
    name = "ipowatch-ipo-overview"

    def __init__(self, http: PoliteSession | None = None):
        self.http = http or PoliteSession()

    def fetch(self, ipo_name: str) -> dict:
        index = self.http.get(config.URLS["ipowatch"])
        url = find_ipowatch_overview_url(index, ipo_name)
        if url is None:
            homepage = self.http.get(urljoin(config.URLS["ipowatch"], "/"))
            url = find_ipowatch_overview_url(homepage, ipo_name)
        if url is None:
            raise FetchError(f"No IPOWatch overview link found for '{ipo_name}'")
        html = self.http.get(url)
        return parse_ipowatch_overview(T.read_tables(html), html)
