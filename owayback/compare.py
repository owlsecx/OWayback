from __future__ import annotations

from .deps import Any, HTMLParser, difflib, html, json, re, urljoin
from .archive import Archive, ArchiveError, format_time, now
from .constants_meta import DEV, SITE, TOOL_NAME, VERSION
from .htmlkit import html_page, html_table, html_tiles


# ═══════════════════════════════════════════════════════════════════════════════
#  COMPARISON OF TWO SNAPSHOTS OF A PAGE
# ═══════════════════════════════════════════════════════════════════════════════


class _Page(HTMLParser):
    """Visible text and the addresses a page uses."""
    HIDDEN = {"script", "style", "noscript", "template", "svg"}
    INLINE = {"a", "b", "i", "em", "strong", "span", "small", "u", "code", "abbr", "sub", "sup", "font", "label", "mark"}
    PLACES = {"a": "href", "link": "href", "script": "src", "iframe": "src", "form": "action", "img": "src"}
    KINDS  = {"a": "links", "link": "resources", "script": "scripts", "iframe": "frames", "form": "forms", "img": "images"}

    def __init__(self, base: str):
        super().__init__(convert_charrefs=True)
        self.base, self.hidden, self.words = base, 0, []
        self.places: dict[str, set[str]] = {k: set() for k in self.KINDS.values()}

    def handle_starttag(self, tag, attrs):
        if tag in self.HIDDEN:
            self.hidden += 1
        if tag not in self.INLINE:
            self.words.append("\n")
        value = dict(attrs).get(self.PLACES.get(tag, ""))
        if value and not value.startswith(("#", "javascript:", "data:")):
            try:
                self.places[self.KINDS[tag]].add(urljoin(self.base, value.strip()))
            except ValueError:
                pass

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in self.HIDDEN:
            self.hidden -= 1

    def handle_endtag(self, tag):
        if tag in self.HIDDEN and self.hidden:
            self.hidden -= 1
        if tag not in self.INLINE:
            self.words.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            # a line break in the source is only a space on the page
            self.words.append(re.sub(r"\s+", " ", data))


def read_page(text: str, url: str) -> tuple[list[str], dict[str, set[str]]]:
    """(lines of visible text, addresses by kind); plain text stays as it is."""
    if not re.search(r"<(html|body|head|div|p|a|table|title|!doctype)\b", text[:20000], re.IGNORECASE):
        return [x.rstrip() for x in text.splitlines()], {}
    page = _Page(url)
    page.feed(text)
    page.close()
    lines = [re.sub(r"\s+", " ", x).strip() for x in "".join(page.words).split("\n")]
    return [x for x in lines if x], page.places


def _clean(text: str) -> str:
    return "".join(c if c.isprintable() else " " for c in text)


def compare_pages(url: str, old: tuple[str, str], new: tuple[str, str]) -> dict[str, Any]:
    """old, new: (timestamp, content). What was removed and what was added."""
    base = url if "://" in url else "http://" + url
    (a, places_a), (b, places_b) = read_page(old[1], base), read_page(new[1], base)
    lines = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            lines += [("-", _clean(x)) for x in a[i1:i2]] + [("+", _clean(x)) for x in b[j1:j2]]
    places = []
    for kind in places_a.keys() | places_b.keys():
        before, after = places_a.get(kind, set()), places_b.get(kind, set())
        places += [("-", kind, _clean(x)) for x in before - after] + [("+", kind, _clean(x)) for x in after - before]
    return {"tool": TOOL_NAME, "version": VERSION, "url": url, "old": old[0], "new": new[0], "generated": now(),
            "identical": old[1] == new[1], "text": lines, "addresses": sorted(places, key=lambda x: (x[1], x[2], x[0]))}


def compare_snapshots(archive: Archive, url: str, old: str = "", new: str = "") -> dict[str, Any]:
    """Compare two moments; without them the first and the last snapshot."""
    if not old or not new:
        shots = [s for s in archive.snapshots(url) if s.get("statuscode") == "200"]
        if len(shots) < 2:
            raise ArchiveError("the archive has fewer than two different snapshots of this page")
        old, new = old or shots[0]["timestamp"], new or shots[-1]["timestamp"]
    return compare_pages(url, archive.page(url, old), archive.page(url, new))


def changed(diff: dict[str, Any]) -> bool:
    return bool(diff["text"] or diff["addresses"])


def diff_lines(diff: dict[str, Any]) -> list[str]:
    """The comparison as plain text."""
    out = [f"{diff['url']}", f"- {format_time(diff['old'])}", f"+ {format_time(diff['new'])}", ""]
    if not changed(diff):
        return out + ["No difference in text or addresses."
                      + ("" if diff["identical"] else " The code of the page differs.")]
    out += [f"{sign} {text}" for sign, text in diff["text"]]
    if diff["addresses"]:
        out += ["", "Addresses in the page:"] + [f"{sign} [{kind}] {text}" for sign, kind, text in diff["addresses"]]
    return out


def diff_to_html(diff: dict[str, Any]) -> str:
    count = lambda rows, sign: sum(r[0] == sign for r in rows)
    mark  = {"+": "background:#2e9e4f22", "-": "background:#d03b3b22"}
    body = html_tiles([("Text removed", count(diff["text"], "-"), "lines"), ("Text added", count(diff["text"], "+"), "lines"),
                       ("Addresses removed", count(diff["addresses"], "-"), ""),
                       ("Addresses added", count(diff["addresses"], "+"), "")])
    if diff["text"]:
        body += '<h2>Text</h2><div class="card">' + "".join(
            f'<div style="{mark[s]};padding:3px 8px;margin:2px 0;overflow-wrap:anywhere">{s} {html.escape(t)}</div>'
            for s, t in diff["text"]) + "</div>"
    if diff["addresses"]:
        body += "<h2>Addresses in the page</h2>" + html_table(["Change", "Kind", "Address"], [
            ["added" if s == "+" else "removed", k, (html.escape(t), "b")] for s, k, t in diff["addresses"]])
    if not changed(diff):
        body += "<h2>No difference in text or addresses</h2>"
    return html_page(TOOL_NAME, VERSION, f"{DEV} · {SITE}", "comparison of two snapshots", [
        ("Page", diff["url"]), ("Older", format_time(diff["old"])), ("Newer", format_time(diff["new"]))], body)


DIFF_FORMATS = {
    ".txt":  lambda d: "\n".join(diff_lines(d)) + "\n",
    ".json": lambda d: json.dumps(d, indent=2, ensure_ascii=False) + "\n",
    ".html": diff_to_html,
}
