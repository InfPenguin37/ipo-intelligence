"""A polite HTTP client: honours robots.txt, rate-limits, retries, and keeps raw responses for debugging."""
from __future__ import annotations

import codecs
import hashlib
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from requests.adapters import HTTPAdapter
from urllib3.exceptions import InvalidHeader
from urllib3.util.retry import Retry

from .. import config
from .base import FetchError


class PoliteSession:
    def __init__(self, min_delay: float | None = None, respect_robots: bool = True, keep_raw: bool = True):
        self.min_delay = config.MIN_REQUEST_DELAY_S if min_delay is None else min_delay
        self.respect_robots = respect_robots
        self.keep_raw = keep_raw
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": config.USER_AGENT, "Accept-Language": "en-IN,en;q=0.9"})
        self.s.mount("https://", HTTPAdapter(max_retries=0))
        self.s.mount("http://", HTTPAdapter(max_retries=0))
        self._last = 0.0
        self._robots: dict[str, RobotFileParser | None] = {}

    def _request(self, url, timeout, *, for_robots=False):
        """Keep redirects and legacy transient retries behind the live gate."""
        retries = 0
        redirects = 0
        while True:
            if not config.scrapers_enabled():
                raise FetchError("Live collection disabled")
            try:
                response = self.s.get(url, timeout=timeout, allow_redirects=False)
            except (requests.ConnectionError, requests.Timeout):
                if retries >= 3 or not config.scrapers_enabled():
                    raise
                retries += 1
                if retries > 1:
                    time.sleep(1.5 * 2 ** (retries - 1))
                continue
            if response.status_code in (301, 302, 303, 307, 308) and response.headers.get("Location"):
                url = urljoin(url, response.headers["Location"])
                response.close()
                redirects += 1
                if redirects > 30:
                    raise FetchError("Redirect limit reached")
                if not config.scrapers_enabled():
                    raise FetchError("Live collection disabled")
                if not for_robots and not self.allowed(url):
                    raise FetchError("Redirect destination denied by robots.txt")
                continue
            if (response.status_code not in (429, 500, 502, 503, 504)
                    or retries >= 3 or not config.scrapers_enabled()):
                return response
            retries += 1
            try:
                delay = Retry().get_retry_after(response)
            except InvalidHeader:
                delay = None
            response.close()
            if delay or retries > 1:
                time.sleep(delay or 1.5 * 2 ** (retries - 1))

    def allowed(self, url: str) -> bool:
        if not config.scrapers_enabled():
            return False
        if not self.respect_robots:
            return True
        host = urlparse(url)
        base = f"{host.scheme}://{host.netloc}"
        if base not in self._robots:
            rp = RobotFileParser()
            try:
                r = self._request(f"{base}/robots.txt", timeout=15, for_robots=True)
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
                self._robots[base] = rp
            except requests.RequestException:
                self._robots[base] = None  # can't read robots.txt; the real request will fail loudly if the site is down
        rp = self._robots[base]
        return True if rp is None else rp.can_fetch(config.USER_AGENT, url)

    def get(self, url: str, as_json: bool = False):
        if not config.scrapers_enabled():
            raise FetchError("Live collection disabled")
        if not self.allowed(url):
            raise FetchError(f"robots.txt disallows fetching {url}")
        wait = self.min_delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        if not config.scrapers_enabled():
            raise FetchError("Live collection disabled")
        try:
            r = self._request(url, timeout=25)
        except requests.RequestException as e:
            raise FetchError(f"{url}: {e}") from e
        finally:
            self._last = time.time()
        if r.status_code >= 400:
            raise FetchError(f"{url}: HTTP {r.status_code}")
        if self.keep_raw:
            config.ensure_dirs()
            path = config.RAW_DIR / f"{hashlib.sha1(url.encode()).hexdigest()[:12]}.txt"
            path.write_text(f"{url}\n\n{r.text}", encoding="utf-8")
        try:
            return r.json() if as_json else r.text
        except ValueError as e:
            raise FetchError(f"{url}: response is not JSON") from e


class ObservationFetchError(FetchError):
    def __init__(self, reason, *, retryable=False):
        super().__init__(reason)
        self.retryable = retryable


# A second job or alternate calendar endpoint must not bypass a refusal.
ACCESS_STOPS = frozenset({
    "http_401", "http_402", "http_403", "http_407", "http_451", "http_511",
    "robots_denied", "invalid_robots", "access_challenge", "unsupported_destination",
    "cross_host_redirect", "rate_limited", "source_cooldown",
})


def retryable_status(code):
    return code in (408, 429) or 500 <= code <= 504


def decode_response(body: bytes, encoding: str | None) -> str:
    """Reject unreadable managed responses before passing them to parsers."""
    if encoding is None:
        encoding = "utf-8"
        for marker, name in (
            (codecs.BOM_UTF8, "utf-8-sig"),
            (codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
            (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16"),
        ):
            if body.startswith(marker):
                encoding = name
                break
    try:
        return body.decode(encoding)
    except (LookupError, UnicodeError, TypeError, ValueError):
        raise ObservationFetchError("invalid_response_encoding") from None


def managed_destination(url, *, origin=None):
    """Validate before robots lookup, including lazy urllib port parsing."""
    try:
        if origin is not None:
            url = urljoin(origin, url)
        parts = urlparse(url)
        port = parts.port
    except ValueError:
        raise ObservationFetchError("unsupported_destination") from None
    if origin is not None and parts.hostname != urlparse(origin).hostname:
        raise ObservationFetchError("cross_host_redirect")
    if (parts.scheme != "https" or parts.hostname not in {
            "chittorgarh.com", "www.chittorgarh.com", "webnodejs.chittorgarh.com"}
            or parts.username is not None or parts.password is not None or port not in (None, 443)):
        raise ObservationFetchError("unsupported_destination")
    return parts


def same_calendar_endpoint(initial_url, target):
    """Allow only canonicalization of the trailing slash, including across hops."""
    original = urlparse(initial_url)
    alternate = original.path.removesuffix("/") if original.path.endswith("/") else original.path + "/"
    return target in (original, original._replace(path=alternate))


class ObservationSession(PoliteSession):
    """Managed HTTP for the local observation jobs."""
    def __init__(self, db):
        super().__init__(keep_raw=False)
        self.db = db

    def start(self, claim, clock, end):
        self.claim = claim
        self.clock = clock
        self.end = end
        self.requests = 0
        self.received_at = None
        self.blocked_until = None
        self.robots_failed = False

    def remaining(self):
        budget = 90 - self.claim.elapsed()
        if self.end is not None:
            budget = min(budget, (self.end - self.clock()).total_seconds())
        if budget <= 0:
            raise ObservationFetchError("request_budget_expired", retryable=True)
        return budget

    def _response(self, url, *, for_robots=False):
        from datetime import timedelta
        from email.utils import parsedate_to_datetime
        from ..collection_control import provider_retry_at, utc, write_transaction
        from ..checkpoints import instant
        initial_url = url
        check_destination = getattr(self.claim, "check_destination", None)
        for _ in range(4):
            host = managed_destination(url).hostname
            if check_destination:
                check_destination(url, for_robots=for_robots, initial_url=initial_url)
            while True:
                if not config.scrapers_enabled():
                    raise ObservationFetchError("live_collection_disabled")
                at = self.clock()
                budget = self.remaining()
                with write_transaction(self.db):
                    at = self.clock()
                    self.claim.verify(at)
                    row = self.db.execute("SELECT next_at, blocked_until FROM collection_source_limits "
                                          "WHERE host=?", (host,)).fetchone()
                    if row and row[1] and instant(row[1]) > at:
                        self.blocked_until = row[1]
                        raise ObservationFetchError("source_cooldown", retryable=True)
                    wait = (instant(row[0]) - at).total_seconds() if row else 0
                    if wait <= 0:
                        self.db.execute(
                            """INSERT INTO collection_source_limits VALUES (?,?,NULL)
                            ON CONFLICT(host) DO UPDATE SET next_at=excluded.next_at""",
                            (host, utc(at + timedelta(seconds=config.MIN_REQUEST_DELAY_S))),
                        )
                        break
                if wait >= budget:
                    raise ObservationFetchError("request_budget_expired", retryable=True)
                time.sleep(wait)
            budget = self.remaining()
            if not config.scrapers_enabled():
                raise ObservationFetchError("live_collection_disabled")
            at = self.clock()
            self.claim.verify(at)
            if check_scope := getattr(self.claim, "check_scope", None):
                check_scope(at)
            self.blocked_until = provider_retry_at(self.db, url, self.clock())
            if self.blocked_until:
                raise ObservationFetchError("source_cooldown", retryable=True)
            budget = self.remaining()
            if not config.scrapers_enabled():
                raise ObservationFetchError("live_collection_disabled")
            self.requests += 1
            try:
                try:
                    # Requests can prepare a redirect even with redirects disabled.
                    response = self.s.get(url, timeout=(min(5, budget), min(25, budget)),
                                          stream=True, allow_redirects=False)
                except ValueError:
                    raise ObservationFetchError("unsupported_destination") from None
                with response:
                    code = response.status_code
                    if code in (301, 302, 303, 307, 308) and response.headers.get("Location"):
                        destination = managed_destination(response.headers["Location"], origin=url)
                        target = destination.geturl()
                        if check_destination:
                            check_destination(target, for_robots=for_robots, initial_url=initial_url)
                        if for_robots:
                            if target != initial_url:
                                raise ObservationFetchError("unsupported_destination")
                        elif self.claim.key[0] == "calendar" and not same_calendar_endpoint(initial_url, destination):
                            raise ObservationFetchError("unsupported_destination")
                        elif not self.allowed(target):
                            raise ObservationFetchError("robots_denied")
                        url = target
                        continue
                    if code == 429:
                        raw = response.headers.get("Retry-After", "")
                        now = self.clock()
                        try:
                            until = now + timedelta(seconds=int(raw)) if raw.isdecimal() else parsedate_to_datetime(raw)
                            if until.utcoffset() is None or until <= now:
                                raise ValueError
                        except (ValueError, TypeError, OverflowError):
                            until = now + timedelta(minutes=5 * min(self.claim.attempt, 2))
                        with write_transaction(self.db):
                            self.db.execute("""UPDATE collection_source_limits
                                SET blocked_until=MAX(COALESCE(blocked_until, ''), ?) WHERE host=?""",
                                (utc(until), host))
                        self.blocked_until = utc(until)
                        raise ObservationFetchError("rate_limited", retryable=True)
                    if code != 200:
                        raise ObservationFetchError(f"http_{code}", retryable=retryable_status(code))
                    chunks = []
                    size = 0
                    for chunk in response.iter_content(16384):
                        self.remaining()
                        size += len(chunk)
                        if size > 8 * 1024 * 1024:
                            raise ObservationFetchError("response_too_large")
                        chunks.append(chunk)
                    self.remaining()
                    self.received_at = self.clock()
                    body = decode_response(b"".join(chunks), response.encoding)
                    text = body.lstrip().casefold()
                    if text.startswith("<") and any(marker in text for marker in (
                        "verify you are human", "checking your browser", "cf-chl-", "<title>just a moment",
                    )):
                        raise ObservationFetchError("access_challenge")
                    return body
            except requests.RequestException as exc:
                raise ObservationFetchError("network_error", retryable=True) from exc
        raise ObservationFetchError("redirect_limit")

    def allowed(self, url):
        parts = managed_destination(url)
        if check_destination := getattr(self.claim, "check_destination", None):
            check_destination(url)
        base = f"{parts.scheme}://{parts.netloc}"
        if base not in self._robots:
            parser = RobotFileParser()
            try:
                rules = self._response(f"{base}/robots.txt", for_robots=True)
            except ObservationFetchError as exc:
                if str(exc) != "http_404":
                    self.robots_failed = True
                    raise
                rules = ""
            try:
                parser.parse(rules.splitlines())
            except ValueError:
                self.robots_failed = True
                raise ObservationFetchError("invalid_robots") from None
            self._robots[base] = parser
        return self._robots[base].can_fetch(config.USER_AGENT, url)

    def get(self, url, as_json=False):
        import json
        if not self.allowed(url):
            raise ObservationFetchError("robots_denied")
        body = self._response(url)
        if as_json:
            try:
                return json.loads(body)
            except (ValueError, RecursionError) as exc:
                raise ObservationFetchError("invalid_json") from exc
        return body
