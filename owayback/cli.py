from __future__ import annotations

from .deps import Counter, Path, argparse, sys
from .archive import Archive, ArchiveError, clean_date, clean_extensions, clean_target
from .compare import DIFF_FORMATS, changed, compare_snapshots, diff_lines
from .constants_meta import DEFAULT_EXCLUDE, INTERESTING_EXTS, TOOL_NAME, VERSION
from .export import FORMATS, save_text, snapshots_to


# ═══════════════════════════════════════════════════════════════════════════════
#  TERMINAL COMMANDS
# ═══════════════════════════════════════════════════════════════════════════════


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog=TOOL_NAME, description="OWayback — Wayback Machine Archive Scanner",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog="""examples:
  OWayback example.com -o urls.html
  OWayback example.com --kind Sensitive,Code --from 2015 --to 2020
  OWayback example.com/admin/ --exclude none
  OWayback --snapshots https://example.com/
  OWayback --compare https://example.com/ 2019 2024 -o changes.html

Without arguments the window opens. Results go to the screen (one address per
line), messages to the error output.
Exit status: 0 = done, 1 = error or incomplete, 2 = wrong use,
             3 = the two snapshots differ, 130 = interrupted.""")
    p.add_argument("target", nargs="?", help="domain, or an address whose path is the beginning to look for")
    p.add_argument("--no-subdomains", action="store_true", help="only this host")
    p.add_argument("--from", dest="date_from", default="", metavar="DATE", help="snapshots since (YYYY[MM[DD]])")
    p.add_argument("--to", dest="date_to", default="", metavar="DATE", help="snapshots until")
    p.add_argument("--status", default="", metavar="CODE", help="only this HTTP status, e.g. 200")
    p.add_argument("--exclude", default=DEFAULT_EXCLUDE, metavar="EXT", help="endings to leave out, or none")
    p.add_argument("--kind", default="", metavar="A,B", help=f"only these kinds: {', '.join(INTERESTING_EXTS)}")
    p.add_argument("--max-pages", type=int, default=0, metavar="N", help="at most N result pages (0 = all)")
    p.add_argument("--snapshots", metavar="URL", help="when the content of one page changed")
    p.add_argument("--compare", nargs="+", metavar=("URL", "DATE"),
                   help="compare two snapshots of a page; without dates the first and the last")
    p.add_argument("-o", "--output", metavar="FILE", help="save as .txt .csv .json or .html")
    p.add_argument("--self-test", action="store_true", help="offline check, no network")
    p.add_argument("--version", action="version", version=f"{TOOL_NAME} {VERSION}")
    return p


def _note(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def _save(path: str, text: str) -> bool:
    try:
        save_text(path, text)
    except OSError as e:
        _note(f"[!] Not saved: {e}")
        return False
    _note(f"[+] Saved: {path}")
    return True


def run_cli(args, parser) -> int:
    kind = Path(args.output).suffix.lower() if args.output else ""
    allowed = list(DIFF_FORMATS) if args.compare else list(FORMATS)
    if args.output and kind not in allowed:
        parser.error(f"--output needs a name ending in {' '.join(allowed)}")
    if sum(map(bool, (args.target, args.snapshots, args.compare))) != 1:
        parser.error("give a domain, or --snapshots, or --compare")
    if args.compare and len(args.compare) not in (1, 3):
        parser.error("--compare takes an address, or an address and two dates")
    if args.max_pages < 0 or args.status and not args.status.isdigit():
        parser.error("--status is a number, --max-pages is not negative")
    kinds = {k.lower(): k for k in INTERESTING_EXTS}
    wanted = [k.strip().lower() for k in args.kind.split(",") if k.strip()]
    if any(k not in kinds for k in wanted):
        parser.error(f"--kind: {', '.join(INTERESTING_EXTS)}")
    try:
        since, until = clean_date(args.date_from), clean_date(args.date_to)
        archive = Archive()
        if args.snapshots:
            return _show_snapshots(archive, clean_target(args.snapshots), since, until, args.output, kind)
        if args.compare:
            url   = clean_target(args.compare[0])
            dates = [clean_date(d) for d in args.compare[1:]]
            diff  = compare_snapshots(archive, url, *dates)
            print("\n".join(diff_lines(diff)))
            if args.output and not _save(args.output, DIFF_FORMATS[kind](diff)):
                return 1
            return 3 if changed(diff) else 0
        exclude = [] if args.exclude.lower() == "none" else clean_extensions(args.exclude)
        return _scan(archive, clean_target(args.target), {
            "subdomains": not args.no_subdomains, "date_from": since, "date_to": until, "status": args.status,
            "exclude": exclude, "max_pages": args.max_pages}, [kinds[k] for k in wanted], args.output, kind)
    except (ValueError, ArchiveError) as e:
        _note(f"[!] {e}")
        return 1


def _show_snapshots(archive, url, since, until, output, kind) -> int:
    shots = archive.snapshots(url, since, until)
    print(snapshots_to(".txt", url, shots), end="")
    _note(f"[+] {len(shots)} snapshot(s) with changed content")
    if output and not _save(output, snapshots_to(kind, url, shots)):
        return 1
    return 0 if shots else 1


def _scan(archive, target, options, wanted, output, kind) -> int:
    entries, errors, interrupted = [], 0, False
    try:
        for event, data in archive.scan(target, **options):
            if event == "pages":
                _note(f"[*] {data} result page(s)")
            elif event == "error":
                errors += 1
                _note(f"[!] {data}")
            elif event == "batch":
                new = [e for e in data if not wanted or e["category"] in wanted]
                entries += new
                if not output:
                    print("".join(e["url"] + "\n" for e in new), end="", flush=True)
            else:
                _note(f"[*] page {data[0]}/{data[1]}: {len(entries)} address(es)")
    except KeyboardInterrupt:
        interrupted = True
        _note("\n[!] Interrupted — keeping what is there")
    counts = Counter(e["category"] or "normal" for e in entries)
    _note(f"[+] {len(entries)} address(es)" + "".join(f"  {k}: {n}" for k, n in counts.most_common()))
    if errors:
        _note(f"[!] Incomplete: {errors} page(s) could not be read")
    if output and not _save(output, FORMATS[kind](target, entries)):
        return 1
    return 130 if interrupted else 1 if errors else 0
