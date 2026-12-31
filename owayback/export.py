from __future__ import annotations

from .deps import Any, Counter, Path, csv, html, io, json
from .archive import format_time, now
from .constants_meta import ARCHIVE, DEV, SITE, TOOL_NAME, VERSION
from .htmlkit import html_chip, html_page, html_search, html_table, html_tiles
from .url_helpers import _fmt_num


# ═══════════════════════════════════════════════════════════════════════════════
#  EXPORTS
# ═══════════════════════════════════════════════════════════════════════════════


def _sorted(entries: list[dict]) -> list[dict]:
    return sorted(entries, key=lambda e: e["url"])


def to_txt(domain: str, entries: list[dict]) -> str:
    return (f"{TOOL_NAME} {VERSION}  ·  {DEV}  ·  {SITE}\n"
            f"Domain  : {domain}\nDate    : {now()}\nTotal   : {_fmt_num(len(entries))}\n"
            + "=" * 72 + "\n\n" + "".join(e["url"] + "\n" for e in _sorted(entries)))


def csv_text(header: list[str], rows: list[list[Any]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    # a spreadsheet must not run a text as a formula
    w.writerows(["'" + c if isinstance(c, str) and c[:1] in ("=", "+", "-", "@") and c != "-" else c for c in r] for r in rows)
    return buf.getvalue()


def to_csv(domain: str, entries: list[dict]) -> str:
    return csv_text(["url", "extension", "category", "status", "mime", "timestamp"], [
        [e["url"], e["ext"], e["category"] or "normal", e["status"], e["mime"], format_time(e["timestamp"])]
        for e in _sorted(entries)])


def to_json(domain: str, entries: list[dict]) -> str:
    return json.dumps({
        "tool": TOOL_NAME, "version": VERSION, "dev": DEV, "site": SITE, "exported": now(),
        "domain": domain, "total": len(entries),
        "urls": [{"url": e["url"], "extension": e["ext"], "category": e["category"] or "normal",
                  "status": e["status"], "mime": e["mime"], "timestamp": format_time(e["timestamp"])}
                 for e in _sorted(entries)],
    }, indent=2, ensure_ascii=False) + "\n"


_SEVERITY = {"Sensitive": "high", "Code": "medium", "Docs": "low", "API": "low", "Media": "info"}


def to_html(domain: str, entries: list[dict]) -> str:
    counts = Counter(e["category"] or "normal" for e in entries)
    body = html_tiles([("Addresses", _fmt_num(len(entries)), "")] + [
        (kind, _fmt_num(counts[kind]), "") for kind in _SEVERITY])
    rows = []
    for e in _sorted(entries):
        url  = html.escape(e["url"])
        kind = e["category"] or "normal"
        rows.append([(html_chip(kind, _SEVERITY.get(kind, "info")), "n"), (url, "b"), e["status"], e["mime"],
                     (html.escape(format_time(e["timestamp"])), "n"),
                     (f'<a href="{ARCHIVE}/*/{url}" rel="noreferrer">open</a>', "n")])
    body += "<h2>Archived addresses</h2>" + html_search("Filter…") + html_table(
        ["Kind", "Address", "Status", "Type", "First seen", "Archive"], rows, find=True)
    return html_page(TOOL_NAME, VERSION, f"{DEV} · {SITE}", domain, [("Date", now())], body)


FORMATS = {".txt": to_txt, ".csv": to_csv, ".json": to_json, ".html": to_html}


def snapshots_to(kind: str, url: str, shots: list[dict[str, str]]) -> str:
    """List of snapshots as .txt, .csv, .json or .html"""
    header = ["Time", "Status", "Type", "Size", "Fingerprint"]
    rows = [[format_time(s["timestamp"]), s["statuscode"], s["mimetype"], s["length"], s["digest"][:12]] for s in shots]
    if kind == ".csv":
        return csv_text(header, rows)
    if kind == ".json":
        return json.dumps({"tool": TOOL_NAME, "version": VERSION, "url": url, "exported": now(), "snapshots": shots},
                          indent=2, ensure_ascii=False) + "\n"
    if kind == ".html":
        table = [[(f'<a href="{ARCHIVE}/{s["timestamp"]}/{html.escape(url)}" rel="noreferrer">{r[0]}</a>', "n"), *r[1:]]
                 for s, r in zip(shots, rows)]
        return html_page(TOOL_NAME, VERSION, f"{DEV} · {SITE}", "snapshots with changed content",
                         [("Page", url), ("Date", now())], html_table(header, table))
    return "".join(f"{r[0]}  {r[1]:<4} {r[3]:>9}  {r[4]}  {r[2]}\n" for r in rows)


def save_text(path: str, text: str) -> None:
    """Raises OSError."""
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write(text)
