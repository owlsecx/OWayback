

from __future__ import annotations
from .deps import atexit, os, signal, sys, threading, tk
from .archive import _same, clean_target
from .cli import build_parser, run_cli
from .compare import compare_pages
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
        assert clean_target("HTTPS://Example.com:443/") == "example.com"
        assert clean_target("example.com/A/b?c=1") == "example.com/A/b?c=1"
        assert _same("http://Example.com:80/a/") == _same("https://example.com/a") != _same("https://example.com/A")
        print("  [✔] URL normalize/dedup OK"); n += 1
        diff = compare_pages("https://ex.com/", ("1", "<p>one</p><a href='/x'>two</a>"), ("2", "<p>three</p><a href='/y'>two</a>"))
        assert diff["text"] == [("-", "one"), ("+", "three")]
        assert ("+", "links", "https://ex.com/y") in diff["addresses"]
        print("  [✔] comparison of two pages OK"); n += 1
        print(f"  [✔] Sandbox passed ({n}/5). No network used.")
        return 0
    except Exception as exc:
        print(f"  [✘] Self-test failed: {exc}")
        return 1


def single_interrupt() -> None:
    """Make one Ctrl+C count once.

    A packaged program receives it twice, and the second one would break off
    the clean-up that the first one started."""
    armed = True

    def rearm():
        nonlocal armed
        armed = True

    def handler(signum, frame):
        nonlocal armed
        if not armed:           # the second one arrives while the first is raised
            return
        armed = False
        timer = threading.Timer(0.7, rearm)
        timer.daemon = True
        timer.start()
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handler)
    atexit.register(signal.signal, signal.SIGINT, signal.SIG_IGN)


def open_window() -> int:
    if tk is None:
        print("OWayback: the window needs python3-tk; the terminal commands work without it (--help)", file=sys.stderr)
        return 1
    try:
        app = OWaybackApp()
    except tk.TclError as e:
        print(f"OWayback: no window possible ({e}); see OWayback --help for the terminal commands", file=sys.stderr)
        return 1
    app.mainloop()
    return 0


def main():
    single_interrupt()
    try:
        if len(sys.argv) < 2:
            sys.exit(open_window())
        parser = build_parser()
        args = parser.parse_args()
        sys.exit(action_self_test() if args.self_test else run_cli(args, parser))
    except KeyboardInterrupt:
        print("\n[!] Interrupted", file=sys.stderr)
        sys.exit(130)
    except BrokenPipeError:             # OWayback … | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
