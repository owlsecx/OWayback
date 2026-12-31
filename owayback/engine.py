from __future__ import annotations

from .deps import queue, threading
from .archive import Archive, ArchiveError
from .ui import CY, DM, RD, WH


# ═══════════════════════════════════════════════════════════════════════════════
#  SCAN ENGINE  (runs in a daemon thread)
# ═══════════════════════════════════════════════════════════════════════════════


class ScanEngine:
    """Scan in the background; every message carries the number of its run, so
    that a stopped scan cannot write into the next one."""

    def __init__(self, run_id: int, target: str, options: dict,
                 stop_event: threading.Event, result_q: queue.Queue):
        self.run_id  = run_id
        self.target  = target
        self.options = options
        self.stop    = stop_event
        self.q       = result_q

    def _put(self, kind: str, data):
        self.q.put((self.run_id, kind, data))

    def _log(self, msg: str, col: str = WH):
        self._put("log", (msg, col))

    def run(self):
        found, errors = 0, 0
        try:
            self._log(f"[*] Counting result pages for  {self.target}", CY)
            for kind, data in Archive().scan(self.target, stop=self.stop.is_set, **self.options):
                if self.stop.is_set():
                    break
                if kind == "pages":
                    self._log(f"[*] Pages to fetch: {data}", CY)
                    self._put("pages", data)
                elif kind == "batch":
                    found += len(data)
                    self._put("batch", data)
                elif kind == "error":
                    errors += 1
                    self._log(f"[!] {data}", RD)
                else:
                    self._put("page_done", (*data, found))
                    self._log(f"[→] Page {data[0]}/{data[1]} done", DM)
        except ArchiveError as exc:
            errors += 1
            self._log(f"[!] {exc}", RD)
        self._put("done", (found, errors))


def in_background(run_id: int, q: queue.Queue, kind: str, work) -> None:
    """Run work() in a thread; its result, or its error text, goes to the queue."""
    def job():
        try:
            q.put((run_id, kind, work()))
        except ArchiveError as exc:
            q.put((run_id, kind + "_error", str(exc)))
    threading.Thread(target=job, daemon=True).start()
