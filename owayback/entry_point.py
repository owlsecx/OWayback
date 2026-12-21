

from __future__ import annotations
from .gui import OWaybackApp
from .url_helpers import _categorize, _get_ext, _url_tag

# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def action_self_test() -> int:
    """Offline sandboxed check — categorize / normalize helpers only."""
    print("┌─ OWayback OFFLINE SANDBOX SELF-TEST")
    n = 0
    try:
        assert _categorize("https://ex.com/db/backup.sql") == "Sensitive"
        assert _categorize("https://ex.com/app/login.php") == "Code"
        assert _categorize("https://ex.com/api/v1/openapi.json") == "API"
        assert _categorize("https://ex.com/plain.html") == ""
        print("  [✔] interesting-file categorize OK"); n += 1
        assert _url_tag("https://ex.com/.env") == "sensitive"  # basename match
        assert _url_tag("https://ex.com/index.html") == "normal"
        print("  [✔] url tag OK"); n += 1
        assert _get_ext("https://ex.com/x.PEM") == ".pem"
        print("  [✔] extension extract OK"); n += 1
        from urllib.parse import urlsplit, urlunsplit
        def _norm(u: str) -> str:
            p = urlsplit(u.strip())
            path = p.path or "/"
            if path != "/" and path.endswith("/"):
                path = path.rstrip("/")
            return urlunsplit((p.scheme.lower(), p.netloc.lower(), path, p.query, ""))
        a = _norm("HTTPS://Example.com/a/#x")
        b = _norm("https://example.com/a")
        assert a == b == "https://example.com/a", (a, b)
        print("  [✔] URL normalize/dedup OK"); n += 1
        print(f"  [✔] Sandbox passed ({n}/4). No network used.")
        return 0
    except Exception as exc:
        print(f"  [✘] Self-test failed: {exc}")
        return 1


def main():
    import sys
    if "--self-test" in sys.argv:
        raise SystemExit(action_self_test())
    if "--help" in sys.argv or "-h" in sys.argv:
        print("OWayback — Wayback Machine Archive Scanner")
        print("  (no args)     launch GUI")
        print("  --self-test   offline categorize/normalize sandbox")
        print("  -h, --help    this help")
        return
    app = OWaybackApp()
    app.mainloop()
