from __future__ import annotations

from .deps import Any, Iterator, datetime, quote, re, requests, time, urlsplit
from .constants_meta import ARCHIVE, CDX_API, REQUEST_TIMEOUT
from .session import _build_session
from .url_helpers import _categorize, _get_ext


# ═══════════════════════════════════════════════════════════════════════════════
#  THE ARCHIVE  (used by the window and by the terminal commands)
# ═══════════════════════════════════════════════════════════════════════════════


class ArchiveError(Exception):
    """The archive gave no usable answer; the text says why."""


def clean_target(text: str) -> str:
    """Host, or host/path, of what somebody typed or pasted; raises ValueError."""
    text = text.strip().strip("'\"")
    try:
        parts = urlsplit(text if "://" in text else "//" + text)
        host  = (parts.hostname or "").encode("idna").decode("ascii")
        port  = f":{parts.port}" if parts.port not in (None, 80, 443) else ""
    except (UnicodeError, ValueError):
        host, port = "", ""
    if not re.fullmatch(r"[a-z0-9_]([a-z0-9_-]*[a-z0-9_])?(\.[a-z0-9_]([a-z0-9_-]*[a-z0-9_])?)+", host):
        raise ValueError(f"not a domain or address: {text or '(empty)'}")
    path = parts.path + (f"?{parts.query}" if parts.query else "")
    return host + port + (path if path != "/" else "")


def clean_date(text: str) -> str:
    """Date for the archive: digits of a year up to a second; raises ValueError."""
    digits = re.sub(r"[-/:. T]", "", text.strip())
    if digits and not re.fullmatch(r"(19|20)\d\d(\d\d){0,5}", digits):
        raise ValueError(f"not a date (YYYY, YYYYMM, YYYYMMDD …): {text}")
    return digits


def clean_extensions(text: str) -> list[str]:
    """'js, .CSS' → ['.js', '.css']"""
    return ["." + e.strip().lower().lstrip(".") for e in text.split(",") if e.strip(" .")]


def format_time(raw: str) -> str:
    """YYYYMMDDHHMMSS → YYYY-MM-DD HH:MM:SS"""
    if raw and re.fullmatch(r"\d{14}", raw):
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]} {raw[8:10]}:{raw[10:12]}:{raw[12:14]}"
    return raw or "-"


class Archive:
    def __init__(self):
        self.session = _build_session()

    def _get(self, url: str, params: dict | None = None) -> requests.Response:
        try:
            r = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        except requests.Timeout:
            raise ArchiveError("the archive did not answer in time") from None
        except requests.RequestException as e:
            raise ArchiveError(f"no connection to the archive ({type(e).__name__})") from None
        if r.status_code != 200:
            text = {429: "too many requests — wait some minutes", 403: "the owner has excluded this address",
                    404: "not in the archive", 503: "the archive is overloaded or under maintenance",
                    504: "the archive took too long"}
            raise ArchiveError(f"HTTP {r.status_code}: {text.get(r.status_code, r.reason)}")
        return r

    def _rows(self, params: dict) -> list[dict[str, str]]:
        r = self._get(CDX_API, {"output": "json", **params})
        try:
            data = r.json() if r.text.strip() else []
            return [dict(zip(data[0], map(str, row))) for row in data[1:]]
        except (ValueError, TypeError, IndexError, KeyError):
            raise ArchiveError("the archive sent something that is no result list") from None

    # ── All addresses of a site ───────────────────────────────────────────────

    def scan(self, target: str, subdomains: bool = True, date_from: str = "", date_to: str = "",
             status: str = "", exclude: list[str] | None = None, max_pages: int = 0,
             stop=lambda: False) -> Iterator[tuple[str, Any]]:
        """Yields ("pages", n), ("batch", entries), ("error", text) and
        ("page", (number, all, rows)). An error of one page does not end it."""
        host = target.split("/")[0]
        if "/" in target or "?" in target:
            query = {"url": target, "matchType": "prefix"}
        else:
            query = {"url": host, "matchType": "domain" if subdomains else "host"}
        for key, value in (("from", date_from), ("to", date_to), ("filter", f"statuscode:{status}" if status else "")):
            if value:
                query[key] = value
        pages = self._count(query)
        yield "pages", pages
        if max_pages:
            pages = min(pages, max_pages)
        excluded = set(exclude or [])
        seen: set[str] = set()
        rows_read = 0
        for page in range(pages):
            if stop():
                return
            try:
                rows = self._rows({**query, "fl": "original,statuscode,mimetype,timestamp",
                                   "collapse": "urlkey", "page": page})
            except ArchiveError as e:
                yield "error", f"page {page + 1}: {e}"
                rows = []
            rows_read += len(rows)
            batch = []
            for row in rows:
                url = "".join(c for c in row.get("original", "") if c.isprintable())
                key = _same(url)
                ext = _get_ext(url)
                if not url or key in seen or ext in excluded:
                    continue
                seen.add(key)
                batch.append({"url": url, "status": row.get("statuscode", "-"), "mime": row.get("mimetype", "-"),
                              "timestamp": row.get("timestamp", "-"), "ext": ext, "category": _categorize(url)})
            if batch:
                yield "batch", batch
            yield "page", (page + 1, pages, rows_read)
            if page < pages - 1 and not stop():
                time.sleep(0.25)        # be nice to the archive

    def _count(self, query: dict) -> int:
        """Number of result pages. The answer is [["numpages"], ["12"]] or just 12."""
        text = self._get(CDX_API, {**query, "showNumPages": "true"}).text
        numbers = re.findall(r"\d+", text)
        if len(text) > 200 or not numbers:
            raise ArchiveError("the archive did not say how many results there are")
        return int(numbers[-1])

    # ── One page through the years ────────────────────────────────────────────

    def snapshots(self, url: str, date_from: str = "", date_to: str = "") -> list[dict[str, str]]:
        """Snapshots where the content differs from the one before."""
        query = {"url": url, "fl": "timestamp,original,statuscode,mimetype,digest,length", "collapse": "digest"}
        if date_from:
            query["from"] = date_from
        if date_to:
            query["to"] = date_to
        # a revisit has the content of the snapshot before it
        rows = [r for r in self._rows(query) if r.get("mimetype") != "warc/revisit"]
        return [r for i, r in enumerate(rows) if not i or r["digest"] != rows[i - 1]["digest"]]

    def page(self, url: str, timestamp: str) -> tuple[str, str]:
        """(real timestamp, content) of the snapshot nearest to a time, as it
        was archived, without the bar of the archive."""
        r = self._get(f"{ARCHIVE}/{timestamp}id_/{quote(url, safe=':/?&=%#,;+@~!*()$')}")
        found = re.search(r"/web/(\d{14})", r.url)
        kind  = r.headers.get("Content-Type", "")
        if kind and not re.search(r"text|html|xml|json|javascript", kind, re.IGNORECASE):
            raise ArchiveError(f"the snapshot is no text but {kind.split(';')[0]}")
        if not re.search("charset=", kind, re.IGNORECASE):
            meta = re.search(rb"(?i)<meta[^>]+charset=[\"']?([\w-]+)", r.content[:4096])
            r.encoding = meta.group(1).decode("ascii") if meta else "utf-8"
        try:
            return (found.group(1) if found else timestamp), r.text
        except LookupError:
            return (found.group(1) if found else timestamp), r.content.decode("utf-8", errors="replace")


def _same(url: str) -> str:
    """Key of addresses that differ only in the scheme, the case of the host
    or a final slash; paths are case-sensitive."""
    parts = urlsplit(url) if "://" in url else None
    if not parts:
        return url.rstrip("/")
    host = re.sub(r":(80|443)$", "", parts.netloc.lower())
    return host + parts.path.rstrip("/") + (f"?{parts.query}" if parts.query else "")


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
