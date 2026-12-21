

from __future__ import annotations
from .deps import Any, queue, requests, threading, time
from .constants_meta import CDX_API, REQUEST_TIMEOUT
from .session import _build_session
from .ui import CY, DM, RD, WH
from .url_helpers import _categorize, _get_ext

# ═══════════════════════════════════════════════════════════════════════════════
#  SCAN ENGINE  (runs in a daemon thread)
# ═══════════════════════════════════════════════════════════════════════════════

class ScanEngine:
    """Performs paginated CDX API queries and pushes results via a queue."""

    def __init__(
        self,
        domain:       str,
        subdomains:   bool,
        exclude_exts: list[str],
        date_from:    str,
        date_to:      str,
        filter_status:str,
        stop_event:   threading.Event,
        result_q:     queue.Queue,
    ):
        self.domain        = domain.strip().lower()
        self.subdomains    = subdomains
        self.exclude_exts  = set(exclude_exts)
        self.date_from     = date_from.strip()
        self.date_to       = date_to.strip()
        self.filter_status = filter_status.strip()
        self.stop          = stop_event
        self.q             = result_q
        self.session       = _build_session()

    # ── helpers ────────────────────────────────────────────────────────────────

    def _put(self, kind: str, data: Any):
        self.q.put((kind, data))

    def _log(self, msg: str, col: str = WH):
        self._put("log", (msg, col))

    # ── pagination ─────────────────────────────────────────────────────────────

    def _count_pages(self, url_pattern: str, extra: dict) -> int:
        try:
            params = {"url": url_pattern, "showNumPages": "true",
                      "output": "json", **extra}
            r = self.session.get(CDX_API, params=params,
                                  timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            return max(1, int(r.text.strip()))
        except Exception:
            return 1

    def _build_base_params(self, url_pattern: str) -> dict:
        params: dict = {
            "url":      url_pattern,
            "output":   "json",
            "fl":       "original,statuscode,mimetype,timestamp",
            "collapse": "urlkey",
        }
        if self.date_from:
            params["from"] = self.date_from
        if self.date_to:
            params["to"] = self.date_to
        if self.filter_status:
            params["filter"] = f"statuscode:{self.filter_status}"
        return params

    # ── main loop ──────────────────────────────────────────────────────────────

    def run(self):
        try:
            url_pattern = (
                f"*.{self.domain}/*"
                if self.subdomains
                else f"{self.domain}/*"
            )

            base_params = self._build_base_params(url_pattern)

            self._log(f"[*] Counting CDX pages for  {url_pattern}", CY)
            total_pages = self._count_pages(url_pattern, {
                k: v for k, v in base_params.items()
                if k not in ("output", "fl", "collapse")
            })
            self._log(f"[*] Pages to fetch: {total_pages}", CY)
            self._put("pages", total_pages)

            seen: set[str] = set()
            grand_total    = 0
            filtered_total = 0

            for page in range(total_pages):
                if self.stop.is_set():
                    break

                params = {**base_params, "page": page}
                self._log(
                    f"[→] Fetching page {page + 1}/{total_pages}…", DM)

                try:
                    resp = self.session.get(
                        CDX_API, params=params,
                        timeout=REQUEST_TIMEOUT)
                    resp.raise_for_status()
                    data = resp.json()
                except requests.exceptions.RequestException as exc:
                    self._log(f"[!] Request error page {page}: {exc}", RD)
                    continue
                except ValueError:
                    self._log(f"[!] JSON parse error on page {page}", RD)
                    continue

                if not data or len(data) <= 1:
                    continue

                header   = data[0]
                rows     = data[1:]
                grand_total += len(rows)

                try:
                    i_url    = header.index("original")
                    i_status = header.index("statuscode")
                    i_mime   = header.index("mimetype")
                    i_ts     = header.index("timestamp")
                except ValueError:
                    # Fallback: only original
                    i_url    = 0
                    i_status = i_mime = i_ts = None

                batch: list[dict] = []
                for row in rows:
                    if self.stop.is_set():
                        break

                    url = row[i_url] if i_url is not None else row[0]

                    # Dedup
                    norm = url.lower().rstrip("/")
                    if norm in seen:
                        continue
                    seen.add(norm)

                    # Extension filter
                    ext = _get_ext(url)
                    if ext in self.exclude_exts:
                        continue

                    filtered_total += 1
                    entry = {
                        "url":       url,
                        "status":    row[i_status] if i_status is not None and i_status < len(row) else "-",
                        "mime":      row[i_mime]   if i_mime   is not None and i_mime   < len(row) else "-",
                        "timestamp": row[i_ts]     if i_ts     is not None and i_ts     < len(row) else "-",
                        "ext":       ext,
                        "category":  _categorize(url),
                    }
                    batch.append(entry)

                if batch:
                    self._put("batch", batch)

                self._put("page_done", (page + 1, total_pages,
                                         grand_total, filtered_total))

                # Small courtesy delay to be nice to the CDX API
                if not self.stop.is_set() and page < total_pages - 1:
                    time.sleep(0.25)

            self._put("done", filtered_total)

        except Exception as exc:
            self._put("log", (f"[!] Fatal engine error: {exc}", RD))
            self._put("done", 0)
