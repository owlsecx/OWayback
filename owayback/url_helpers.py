

from __future__ import annotations
from .deps import datetime, os, urlparse
from .constants_meta import INTERESTING_EXTS

# ═══════════════════════════════════════════════════════════════════════════════
#  URL HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _get_ext(url: str) -> str:
    try:
        path = urlparse(url).path
        ext  = os.path.splitext(path)[1].lower()
        return ext if len(ext) <= 10 else ""
    except Exception:
        return ""


def _categorize(url: str) -> str:
    ext = _get_ext(url)
    for cat, exts in INTERESTING_EXTS.items():
        if ext in exts:
            return cat
    # Dotfiles / basename match — os.path.splitext(".env") yields no ext
    try:
        from urllib.parse import urlparse
        base = os.path.basename(urlparse(url).path).lower()
    except Exception:
        base = ""
    if base:
        for cat, exts in INTERESTING_EXTS.items():
            if base in exts:
                return cat
    return ""


def _url_tag(url: str) -> str:
    cat = _categorize(url)
    return cat.lower() if cat else "normal"


def _ts() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _fmt_num(n: int) -> str:
    """Format large numbers with comma separators."""
    return f"{n:,}"
