

from __future__ import annotations
from .deps import HTTPAdapter, Retry, requests
from .constants_meta import MAX_RETRIES, SITE, TOOL_NAME, VERSION

# ═══════════════════════════════════════════════════════════════════════════════
#  NETWORK SESSION  (retry + backoff)
# ═══════════════════════════════════════════════════════════════════════════════

def _build_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=MAX_RETRIES,
        backoff_factor=1.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("https://", adapter)
    s.mount("http://",  adapter)
    s.headers.update({
        "User-Agent": f"{TOOL_NAME}/{VERSION} (+{SITE})"
    })
    return s
