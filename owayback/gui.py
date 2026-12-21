

from __future__ import annotations
from .deps import csv, datetime, defaultdict, filedialog, json, messagebox, platform, queue, scrolledtext, threading, tk, ttk, webbrowser
from .constants_meta import CATEGORY, DEFAULT_EXCLUDE, DEV, SITE, STATUS_COLORS, TOOL_NAME, VERSION, YEAR
from .engine import ScanEngine
from .ui import BG, BL, BORDER, CY, DM, FONT_BOLD, FONT_MONO, FONT_S, FONT_SMALL, FONT_STAT, GR, MG, OR, RD, SB, SB2, WH, YL
from .url_helpers import _fmt_num, _ts

# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APPLICATION WINDOW
# ═══════════════════════════════════════════════════════════════════════════════

class OWaybackApp(tk.Tk):

    # ── init ───────────────────────────────────────────────────────────────────

    def __init__(self):
        super().__init__()

        self._stop_event    = threading.Event()
        self._result_q: queue.Queue = queue.Queue()
        self._all_urls:  list[dict] = []
        self._seen_urls: set[str]   = set()
        self._scan_start: datetime  = datetime.now()
        self._scan_thread: threading.Thread | None = None
        self._history: list[str]    = []
        self._sort_col:  str        = "category"
        self._sort_rev:  bool       = False

        self.tk.call("tk", "scaling", 1.0)
        self.title(
            f"  {TOOL_NAME}  ·  Wayback Machine Archive Scanner  "
            f"·  {VERSION}  ·  {SITE}")
        self.configure(bg=BG)
        self.minsize(1200, 720)
        self.protocol("WM_DELETE_WINDOW", self._safe_exit)

        # Maximise
        if platform.system() != "Windows":
            try:   self.attributes("-zoomed", True)
            except Exception: pass
        else:
            try:   self.state("zoomed")
            except Exception: pass

        self._build_styles()
        self._build_ui()
        self._bind_shortcuts()
        self._poll_queue()      # start queue consumer

    # ── styles ─────────────────────────────────────────────────────────────────

    def _build_styles(self):
        s = ttk.Style()
        s.theme_use("clam")

        s.configure("Treeview",
            background=BG, foreground=WH,
            fieldbackground=BG, rowheight=22,
            font=FONT_S, borderwidth=0)
        s.configure("Treeview.Heading",
            background=SB2, foreground=YL,
            font=FONT_BOLD, relief="flat")
        s.map("Treeview",
            background=[("selected", BORDER)],
            foreground=[("selected", CY)])

        s.configure("TNotebook",
            background=BG, borderwidth=0)
        s.configure("TNotebook.Tab",
            background=SB, foreground=DM,
            font=FONT_BOLD, padding=[14, 5], borderwidth=0)
        s.map("TNotebook.Tab",
            background=[("selected", BG)],
            foreground=[("selected", CY)])

        s.configure("OWL.TCombobox",
            fieldbackground=BG, foreground=WH,
            selectbackground=BORDER,
            selectforeground=CY, arrowcolor=CY)
        s.map("OWL.TCombobox",
            fieldbackground=[("readonly", BG)],
            foreground=[("readonly", WH)])

        s.configure("WB.Horizontal.TProgressbar",
            troughcolor=SB, background=CY,
            bordercolor=BORDER,
            lightcolor=CY, darkcolor=CY)

        s.configure("TScrollbar",
            background=SB2, troughcolor=BG,
            arrowcolor=DM, borderwidth=0)

    # ── keyboard shortcuts ─────────────────────────────────────────────────────

    def _bind_shortcuts(self):
        self.bind_all("<Control-s>",      lambda _: self._start())
        self.bind_all("<Control-x>",      lambda _: self._stop())
        self.bind_all("<Control-l>",      lambda _: self._clear())
        self.bind_all("<Control-e>",      lambda _: self._exp_json())
        self.bind_all("<F5>",             lambda _: self._start())
        self.bind_all("<Escape>",         lambda _: self._stop())

    # ═══════════════════════════════════════════════════════════════════════════
    #  UI CONSTRUCTION
    # ═══════════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        self._build_header()
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        tk.Frame(body, bg=BORDER, width=1).pack(side="left", fill="y")
        self._build_main(body)
        self._build_statusbar()

    # ── HEADER ─────────────────────────────────────────────────────────────────

    def _build_header(self):
        hdr = tk.Frame(self, bg=SB, height=66)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        # Left: logo + name
        lf = tk.Frame(hdr, bg=SB)
        lf.pack(side="left", padx=18, fill="y")

        owl = tk.Label(lf, text="🦉 ", font=("Consolas", 24),
                       fg=CY, bg=SB)
        owl.pack(side="left")

        tf = tk.Frame(lf, bg=SB)
        tf.pack(side="left")
        tk.Label(tf, text=TOOL_NAME,
                 font=("Consolas", 22, "bold"),
                 fg=CY, bg=SB).pack(anchor="w")
        tk.Label(tf,
                 text="Wayback Machine Archive Scanner  ·  "
                      f"{VERSION}  ·  ORecon Suite",
                 font=("Consolas", 9), fg=MG, bg=SB).pack(anchor="w")

        # Right: meta
        rf = tk.Frame(hdr, bg=SB)
        rf.pack(side="right", padx=18, fill="y")
        tk.Label(rf, text=f"{DEV}  ·  {SITE}  ·  {YEAR}",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(anchor="e")
        tk.Label(rf,
                 text="Ctrl+S  Start   Ctrl+X  Stop   "
                      "Ctrl+L  Clear   Ctrl+E  Export JSON",
                 font=FONT_SMALL, fg=BORDER, bg=SB).pack(anchor="e")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

    # ── SIDEBAR ────────────────────────────────────────────────────────────────

    def _build_sidebar(self, parent):
        sb_frame = tk.Frame(parent, bg=SB, width=300)
        sb_frame.pack(side="left", fill="y")
        sb_frame.pack_propagate(False)

        # Scrollable sidebar canvas
        canvas = tk.Canvas(sb_frame, bg=SB, highlightthickness=0,
                           width=298)
        scroll = ttk.Scrollbar(sb_frame, orient="vertical",
                                command=canvas.yview)
        inner  = tk.Frame(canvas, bg=SB)

        inner.bind("<Configure>",
                   lambda e: canvas.configure(
                       scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw",
                              width=296)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # ── Section helper
        def sec(text, colour=YL):
            tk.Frame(inner, bg=BORDER, height=1).pack(
                fill="x", padx=10, pady=(10, 0))
            tk.Label(inner, text=f"┌─ {text}",
                     font=FONT_BOLD, fg=colour, bg=SB,
                     padx=10).pack(anchor="w", pady=(2, 2))

        # ── Helper widgets
        def entry_widget(parent_frame, label, var, placeholder=""):
            f = tk.Frame(parent_frame, bg=SB)
            f.pack(fill="x", pady=2)
            tk.Label(f, text=label, font=FONT_SMALL,
                     fg=DM, bg=SB).pack(anchor="w")
            e = tk.Entry(f, textvariable=var,
                          font=FONT_S, fg=WH, bg=BG,
                          insertbackground=CY, relief="flat",
                          highlightthickness=1,
                          highlightbackground=BORDER,
                          highlightcolor=CY)
            e.pack(fill="x")
            return e

        # ────────────────────────────── TARGET
        sec("TARGET")
        tgt = tk.Frame(inner, bg=SB)
        tgt.pack(fill="x", padx=12, pady=4)

        tk.Label(tgt, text="Domain / URL:",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(anchor="w")

        self._v_domain = tk.StringVar(value="example.com")
        combo_frame = tk.Frame(tgt, bg=SB)
        combo_frame.pack(fill="x", pady=2)

        self._domain_combo = ttk.Combobox(
            combo_frame, textvariable=self._v_domain,
            style="OWL.TCombobox", font=FONT_S,
            values=self._history)
        self._domain_combo.pack(fill="x")

        self._v_subdomains = tk.BooleanVar(value=True)
        tk.Checkbutton(
            tgt, text="Include subdomains  (*.domain/*)",
            variable=self._v_subdomains,
            font=FONT_SMALL, fg=WH, bg=SB,
            activeforeground=CY, activebackground=SB,
            selectcolor=BG).pack(anchor="w", pady=(4, 0))

        # ────────────────────────────── DATE RANGE
        sec("DATE RANGE  (optional)")
        dr = tk.Frame(inner, bg=SB)
        dr.pack(fill="x", padx=12, pady=4)

        row_from = tk.Frame(dr, bg=SB); row_from.pack(fill="x")
        tk.Label(row_from, text="From (YYYYMMDD):",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(side="left")
        self._v_from = tk.StringVar()
        tk.Entry(row_from, textvariable=self._v_from,
                  font=FONT_S, fg=WH, bg=BG,
                  insertbackground=CY, relief="flat",
                  highlightthickness=1, highlightbackground=BORDER,
                  highlightcolor=CY, width=12).pack(
                      side="right", pady=2)

        row_to = tk.Frame(dr, bg=SB); row_to.pack(fill="x")
        tk.Label(row_to, text="To   (YYYYMMDD):",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(side="left")
        self._v_to = tk.StringVar()
        tk.Entry(row_to, textvariable=self._v_to,
                  font=FONT_S, fg=WH, bg=BG,
                  insertbackground=CY, relief="flat",
                  highlightthickness=1, highlightbackground=BORDER,
                  highlightcolor=CY, width=12).pack(
                      side="right", pady=2)

        # ────────────────────────────── HTTP STATUS FILTER
        sec("STATUS CODE FILTER")
        sf = tk.Frame(inner, bg=SB)
        sf.pack(fill="x", padx=12, pady=4)
        tk.Label(sf, text="Filter status code (blank = all):",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(anchor="w")
        self._v_status = tk.StringVar()
        status_row = tk.Frame(sf, bg=SB)
        status_row.pack(fill="x", pady=2)
        for code, col in [("200", GR), ("301", YL),
                           ("404", RD), ("500", MG)]:
            btn = tk.Button(
                status_row, text=code,
                font=FONT_SMALL, fg=col, bg=BG,
                relief="flat", highlightthickness=1,
                highlightbackground=BORDER,
                padx=4, pady=2, cursor="hand2",
                command=lambda c=code: self._v_status.set(c))
            btn.pack(side="left", padx=2)
        tk.Entry(sf, textvariable=self._v_status,
                  font=FONT_S, fg=WH, bg=BG,
                  insertbackground=CY, relief="flat",
                  highlightthickness=1, highlightbackground=BORDER,
                  highlightcolor=CY).pack(fill="x", pady=2)

        # ────────────────────────────── EXTENSION FILTER
        sec("EXTENSION FILTER")
        ef = tk.Frame(inner, bg=SB)
        ef.pack(fill="x", padx=12, pady=4)
        tk.Label(ef, text="Exclude extensions (comma-sep):",
                 font=FONT_SMALL, fg=DM, bg=SB).pack(anchor="w")
        self._v_filter = tk.StringVar(value=DEFAULT_EXCLUDE)
        tk.Entry(ef, textvariable=self._v_filter,
                  font=FONT_S, fg=WH, bg=BG,
                  insertbackground=CY, relief="flat",
                  highlightthickness=1, highlightbackground=BORDER,
                  highlightcolor=CY).pack(fill="x", pady=2)

        self._v_highlight = tk.BooleanVar(value=True)
        tk.Checkbutton(
            ef, text="Highlight interesting files",
            variable=self._v_highlight,
            font=FONT_SMALL, fg=WH, bg=SB,
            activeforeground=CY, activebackground=SB,
            selectcolor=BG).pack(anchor="w")

        # ────────────────────────────── ACTIONS
        sec("ACTIONS", GR)
        act = tk.Frame(inner, bg=SB)
        act.pack(fill="x", padx=12, pady=4)

        self._btn_start = self._mkbtn(
            act, "▶  START SCAN  [Ctrl+S]", GR, self._start)
        self._btn_start.pack(fill="x", pady=2)

        self._btn_stop = self._mkbtn(
            act, "■  STOP  [Ctrl+X]", RD, self._stop)
        self._btn_stop.pack(fill="x", pady=2)
        self._btn_stop.config(state="disabled")

        self._mkbtn(act, "🗑  Clear  [Ctrl+L]", OR,
                    self._clear).pack(fill="x", pady=2)

        # ────────────────────────────── EXPORT
        sec("EXPORT")
        exp = tk.Frame(inner, bg=SB)
        exp.pack(fill="x", padx=12, pady=4)

        for label, fn in [
            ("💾  Export TXT",      self._exp_txt),
            ("💾  Export CSV",      self._exp_csv),
            ("💾  Export JSON",     self._exp_json),
            ("🌐  Export HTML",     self._exp_html),
        ]:
            self._mkbtn(exp, label, DM, fn).pack(fill="x", pady=2)

        # ────────────────────────────── TOOL INFO
        sec("TOOL INFO")
        info = tk.Frame(inner, bg=SB)
        info.pack(fill="x", padx=12, pady=(4, 12))
        for lbl, val, col in [
            ("Tool",     TOOL_NAME,          WH),
            ("Version",  VERSION,            CY),
            ("Suite",    CATEGORY,           MG),
            ("API",      "Wayback CDX API",  BL),
            ("Dev",      DEV,                DM),
            ("Web",      SITE,               DM),
        ]:
            row = tk.Frame(info, bg=SB)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{lbl}:",
                     font=FONT_SMALL, fg=DM, bg=SB,
                     width=8, anchor="w").pack(side="left")
            tk.Label(row, text=val,
                     font=FONT_SMALL, fg=col,
                     bg=SB).pack(side="left")

    # ── MAIN PANEL ─────────────────────────────────────────────────────────────

    def _build_main(self, parent):
        main = tk.Frame(parent, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        self._build_stats_bar(main)
        self._build_progress_bar(main)

        nb = ttk.Notebook(main)
        nb.pack(fill="both", expand=True, padx=0, pady=4)

        t1 = tk.Frame(nb, bg=BG)
        nb.add(t1, text="  ALL URLs  ")
        self._build_tab_urls(t1)

        t2 = tk.Frame(nb, bg=BG)
        nb.add(t2, text="  INTERESTING  ")
        self._build_tab_interesting(t2)

        t3 = tk.Frame(nb, bg=BG)
        nb.add(t3, text="  URL DETAILS  ")
        self._build_tab_details(t3)

        t4 = tk.Frame(nb, bg=BG)
        nb.add(t4, text="  LIVE LOG  ")
        self._build_tab_log(t4)

        t5 = tk.Frame(nb, bg=BG)
        nb.add(t5, text="  ABOUT  ")
        self._build_tab_about(t5)

    # ── STATS BAR ──────────────────────────────────────────────────────────────

    def _build_stats_bar(self, parent):
        stats = tk.Frame(parent, bg=SB, height=74)
        stats.pack(fill="x")
        stats.pack_propagate(False)

        self._stat: dict[str, tk.Label] = {}
        for label, key, col in [
            ("TOTAL",     "total",     WH),
            ("SENSITIVE", "sensitive", RD),
            ("CODE",      "code",      MG),
            ("DOCS",      "docs",      YL),
            ("API FILES", "api",       CY),
            ("MEDIA",     "media",     BL),
            ("ELAPSED",   "elapsed",   OR),
        ]:
            card = tk.Frame(stats, bg=SB2,
                             highlightthickness=1,
                             highlightbackground=BORDER)
            card.pack(side="left", expand=True,
                       fill="both", padx=2, pady=4)
            tk.Label(card, text=label, font=FONT_SMALL,
                     fg=DM, bg=SB2).pack(pady=(6, 0))
            lbl = tk.Label(card, text="—",
                           font=FONT_STAT, fg=col, bg=SB2)
            lbl.pack(pady=(0, 4))
            self._stat[key] = lbl

    # ── PROGRESS ───────────────────────────────────────────────────────────────

    def _build_progress_bar(self, parent):
        pf = tk.Frame(parent, bg=BG)
        pf.pack(fill="x", padx=12, pady=(2, 0))
        self._progress = ttk.Progressbar(
            pf, orient="horizontal", mode="determinate",
            style="WB.Horizontal.TProgressbar",
            maximum=100)
        self._progress.pack(fill="x", side="left", expand=True)
        self._prog_lbl = tk.Label(
            pf, text="", font=FONT_SMALL, fg=DM, bg=BG, width=18)
        self._prog_lbl.pack(side="left", padx=(6, 0))

    # ── TAB: ALL URLs ──────────────────────────────────────────────────────────

    def _build_tab_urls(self, parent):
        top = tk.Frame(parent, bg=SB, height=30)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="┌─ ALL ARCHIVED URLs",
                 font=FONT_BOLD, fg=YL, bg=SB,
                 padx=12).pack(side="left", pady=5)
        self._url_count_lbl = tk.Label(
            top, text="0 URLs", font=FONT_SMALL, fg=DM, bg=SB)
        self._url_count_lbl.pack(side="right", padx=12)

        # Search / filter toolbar
        sf = tk.Frame(parent, bg=BG)
        sf.pack(fill="x", padx=8, pady=(4, 2))

        tk.Label(sf, text="Search:", font=FONT_SMALL,
                 fg=DM, bg=BG).pack(side="left")
        self._v_search = tk.StringVar()
        self._v_search.trace_add("write", lambda *_: self._apply_search())
        tk.Entry(sf, textvariable=self._v_search,
                  font=FONT_S, fg=WH, bg=SB,
                  insertbackground=CY, relief="flat",
                  highlightthickness=1,
                  highlightbackground=BORDER,
                  highlightcolor=CY,
                  width=36).pack(side="left", padx=6)

        tk.Label(sf, text="Category:", font=FONT_SMALL,
                 fg=DM, bg=BG).pack(side="left", padx=(8, 0))
        self._v_cat_filter = tk.StringVar(value="All")
        cat_cb = ttk.Combobox(
            sf, textvariable=self._v_cat_filter,
            style="OWL.TCombobox", font=FONT_SMALL,
            width=11, state="readonly",
            values=["All", "Sensitive", "Code", "Docs",
                    "API", "Media", "normal"])
        cat_cb.pack(side="left", padx=4)
        cat_cb.bind("<<ComboboxSelected>>",
                     lambda _: self._apply_search())

        # URL list
        self._url_area = scrolledtext.ScrolledText(
            parent, font=FONT_S, bg=BG, fg=WH,
            relief="flat", padx=10, pady=6,
            state="disabled",
            selectbackground=BORDER,
            selectforeground=CY)
        self._url_area.pack(fill="both", expand=True)

        for tag, fg in [
            ("sensitive", RD), ("code",  MG),
            ("docs",      YL), ("api",   CY),
            ("media",     BL), ("normal",DM),
        ]:
            self._url_area.tag_config(tag, foreground=fg)
        self._url_area.tag_config(
            "highlight_search",
            background=OR, foreground=BG)

        # Right-click context menu
        self._ctx_menu = tk.Menu(
            self, tearoff=0, bg=SB2, fg=WH,
            activebackground=BORDER,
            activeforeground=CY,
            font=FONT_SMALL)
        self._ctx_menu.add_command(
            label="📋  Copy URL",
            command=self._ctx_copy)
        self._ctx_menu.add_command(
            label="🌐  Open in browser",
            command=self._ctx_open_browser)
        self._ctx_menu.add_separator()
        self._ctx_menu.add_command(
            label="🔍  Search this URL on Wayback",
            command=self._ctx_wayback)

        self._url_area.bind("<Button-3>",   self._show_ctx_menu)
        self._url_area.bind("<Double-1>",   self._dbl_click_copy)

    # ── TAB: INTERESTING ───────────────────────────────────────────────────────

    def _build_tab_interesting(self, parent):
        top = tk.Frame(parent, bg=SB, height=30)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top,
                 text="┌─ INTERESTING FILES  "
                      "(Sensitive · Code · Docs · API · Media)",
                 font=FONT_BOLD, fg=RD, bg=SB,
                 padx=12).pack(side="left", pady=5)

        cols = ("category", "url", "ext", "status", "mime",
                "timestamp")
        self._int_tree = ttk.Treeview(
            parent, columns=cols, show="headings",
            selectmode="extended")

        col_cfg = [
            ("category",  "Category",   90,  "center"),
            ("url",       "URL",        480, "w"),
            ("ext",       "Ext",         55, "center"),
            ("status",    "Status",      60, "center"),
            ("mime",      "MIME",        160, "w"),
            ("timestamp", "First Seen", 130, "center"),
        ]
        for col, hdr, w, anc in col_cfg:
            self._int_tree.heading(
                col, text=hdr,
                command=lambda c=col: self._sort_tree(c))
            self._int_tree.column(col, width=w, anchor=anc,
                                   stretch=(col == "url"))

        vsb = ttk.Scrollbar(parent, orient="vertical",
                             command=self._int_tree.yview)
        hsb = ttk.Scrollbar(parent, orient="horizontal",
                             command=self._int_tree.xview)
        self._int_tree.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        self._int_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left",  fill="y")

        for cat, fg in [
            ("Sensitive", RD), ("Code", MG),
            ("Docs",      YL), ("API",  CY),
            ("Media",     BL),
        ]:
            self._int_tree.tag_configure(cat, foreground=fg)

        self._int_tree.bind("<Double-1>",
                             self._tree_dbl_click)

    # ── TAB: URL DETAILS ───────────────────────────────────────────────────────

    def _build_tab_details(self, parent):
        top = tk.Frame(parent, bg=SB, height=30)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="┌─ URL DETAIL VIEWER",
                 font=FONT_BOLD, fg=BL, bg=SB,
                 padx=12).pack(side="left", pady=5)

        inf = tk.Frame(parent, bg=BG)
        inf.pack(fill="x", padx=12, pady=8)
        tk.Label(inf,
                 text="Double-click any URL in the ALL URLs or "
                      "INTERESTING tabs to inspect it here.",
                 font=FONT_SMALL, fg=DM, bg=BG).pack(anchor="w")

        self._detail_frame = tk.Frame(parent, bg=BG)
        self._detail_frame.pack(fill="both", expand=True,
                                 padx=12, pady=4)
        self._detail_labels: dict[str, tk.Label] = {}
        for field in ("URL", "Extension", "Category",
                       "Status Code", "MIME Type", "Timestamp",
                       "Wayback Link"):
            row = tk.Frame(self._detail_frame, bg=SB2,
                            highlightthickness=1,
                            highlightbackground=BORDER)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"  {field}:",
                     font=FONT_BOLD, fg=DM, bg=SB2,
                     width=16, anchor="w").pack(side="left",
                                                 pady=4, padx=4)
            lbl = tk.Label(row, text="—",
                           font=FONT_MONO, fg=WH, bg=SB2,
                           anchor="w")
            lbl.pack(side="left", fill="x", expand=True,
                      pady=4, padx=4)
            self._detail_labels[field] = lbl

        # Open in Wayback button
        self._btn_open_wb = self._mkbtn(
            parent, "🌐  Open in Wayback Machine", BL,
            self._open_detail_in_wayback)
        self._btn_open_wb.pack(padx=12, pady=6, anchor="w")

        self._current_detail_url = ""

    # ── TAB: LOG ───────────────────────────────────────────────────────────────

    def _build_tab_log(self, parent):
        top = tk.Frame(parent, bg=SB, height=30)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="┌─ LIVE LOG",
                 font=FONT_BOLD, fg=YL, bg=SB,
                 padx=12).pack(side="left", pady=5)
        self._mkbtn(top, "Clear", OR,
                    self._clear_log).pack(
                        side="right", padx=8, pady=3)

        self._log_area = scrolledtext.ScrolledText(
            parent, font=FONT_S, bg=BG, fg=WH,
            relief="flat", padx=12, pady=6,
            state="disabled")
        self._log_area.pack(fill="both", expand=True)
        for tag, fg in [
            ("ok",   GR), ("err", RD),
            ("warn", OR), ("info", CY),
            ("dim",  DM), ("hi",  WH),
        ]:
            self._log_area.tag_config(tag, foreground=fg)

    # ── TAB: ABOUT ─────────────────────────────────────────────────────────────

    def _build_tab_about(self, parent):
        canvas = tk.Canvas(parent, bg=BG,
                           highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        f = tk.Frame(canvas, bg=BG)
        canvas.create_window((0, 0), window=f, anchor="nw")

        tk.Label(f, text=r"""
  ╔══════════════════════════════════╗
  ║   /\___/\                        ║
  ║  ( ◉   ◉ )   OWayback v1.0      ║
  ║  (  =^=  )                       ║
  ║   )     (    owlsec.org          ║
  ║  (_______)                       ║
  ╚══════════════════════════════════╝""",
                 font=("Consolas", 11), fg=CY, bg=BG,
                 justify="left").pack(pady=16, padx=20, anchor="w")

        tk.Label(f, text=TOOL_NAME,
                 font=("Consolas", 28, "bold"),
                 fg=CY, bg=BG).pack(padx=20, anchor="w")
        tk.Label(f, text="Wayback Machine Archive Scanner",
                 font=("Consolas", 13), fg=MG,
                 bg=BG).pack(padx=20, pady=(0, 8), anchor="w")

        rows = [
            ("Version",   VERSION,                  CY),
            ("Developer", DEV,                      WH),
            ("Website",   SITE,                     BL),
            ("Suite",     CATEGORY,                 MG),
            ("API",       "Wayback Machine CDX API",WH),
            ("Platform",  "Linux / Debian-based OS",WH),
            ("Features",
             "Pagination · Date range · Status filter · "
             "MIME · Dedup · Sort · HTML report · Clipboard",
             DM),
            ("Requires",  "pip install requests",   OR),
        ]
        for lbl, val, col in rows:
            row = tk.Frame(f, bg=BG)
            row.pack(fill="x", padx=20, pady=1)
            tk.Label(row, text=f"{lbl}:",
                     font=FONT_BOLD, fg=DM, bg=BG,
                     width=12, anchor="w").pack(side="left")
            tk.Label(row, text=val,
                     font=FONT_MONO, fg=col,
                     bg=BG, wraplength=600,
                     justify="left").pack(side="left")

        tk.Label(f,
                 text="\n  ⚠   Authorised security testing use only. "
                      "Comply with all applicable laws.\n",
                 font=FONT_BOLD, fg=OR, bg=BG,
                 justify="left").pack(padx=20, anchor="w")

    # ── STATUS BAR ─────────────────────────────────────────────────────────────

    def _build_statusbar(self):
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        bar = tk.Frame(self, bg=SB, height=26)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self._dot = tk.Label(
            bar, text="●", font=FONT_SMALL, fg=DM, bg=SB)
        self._dot.pack(side="left", padx=(10, 4))
        self._status_lbl = tk.Label(
            bar,
            text="Ready  —  enter domain and press  ▶ START SCAN",
            font=FONT_SMALL, fg=DM, bg=SB)
        self._status_lbl.pack(side="left")
        tk.Label(bar,
                 text=f"{TOOL_NAME} {VERSION}  ·  {DEV}  ·  {SITE}",
                 font=FONT_SMALL, fg=BORDER, bg=SB).pack(
                     side="right", padx=10)

    # ═══════════════════════════════════════════════════════════════════════════
    #  WIDGET HELPERS
    # ═══════════════════════════════════════════════════════════════════════════

    def _mkbtn(self, parent, text, colour, cmd) -> tk.Button:
        b = tk.Button(
            parent, text=text, font=FONT_BOLD,
            fg=colour, bg=BG,
            activeforeground=BG, activebackground=colour,
            relief="flat", cursor="hand2",
            bd=0, highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=colour,
            padx=10, pady=5, command=cmd)
        b.bind("<Enter>", lambda e: b.config(bg=colour, fg=BG))
        b.bind("<Leave>", lambda e: b.config(bg=BG,     fg=color_of(b)))
        return b

    def _set_status(self, text: str, col: str = DM):
        self._dot.config(fg=col)
        self._status_lbl.config(text=text, fg=col)

    def _log_msg(self, msg: str, col: str = WH):
        tag = {GR:"ok", RD:"err", OR:"warn",
               CY:"info", DM:"dim"}.get(col, "hi")
        ts  = datetime.now().strftime("%H:%M:%S")
        self._log_area.config(state="normal")
        self._log_area.insert("end", f"[{ts}] {msg}\n", tag)
        self._log_area.see("end")
        self._log_area.config(state="disabled")

    def _clear_log(self):
        self._log_area.config(state="normal")
        self._log_area.delete("1.0", "end")
        self._log_area.config(state="disabled")

    # ═══════════════════════════════════════════════════════════════════════════
    #  QUEUE CONSUMER  (runs every 50 ms on main thread)
    # ═══════════════════════════════════════════════════════════════════════════

    def _poll_queue(self):
        try:
            while True:
                kind, data = self._result_q.get_nowait()

                if kind == "log":
                    msg, col = data
                    self._log_msg(msg, col)

                elif kind == "pages":
                    total_pages = data
                    self._total_pages = total_pages
                    if total_pages > 1:
                        self._progress.config(mode="determinate",
                                              maximum=total_pages)

                elif kind == "batch":
                    for entry in data:
                        self._add_entry(entry)

                elif kind == "page_done":
                    page_num, total_pages, raw, filtered = data
                    pct = (page_num / max(1, total_pages)) * 100
                    self._progress["value"] = pct
                    self._prog_lbl.config(
                        text=f"Page {page_num}/{total_pages}  "
                             f"({_fmt_num(filtered)} URLs)")
                    self._set_status(
                        f"Fetching page {page_num}/{total_pages}  ·  "
                        f"Raw: {_fmt_num(raw)}  "
                        f"Filtered: {_fmt_num(filtered)}",
                        CY)

                elif kind == "done":
                    self._on_done(data)

        except queue.Empty:
            pass
        finally:
            self.after(50, self._poll_queue)

    # ═══════════════════════════════════════════════════════════════════════════
    #  SCAN CONTROL
    # ═══════════════════════════════════════════════════════════════════════════

    def _start(self):
        domain = self._v_domain.get().strip()
        if not domain:
            messagebox.showwarning(TOOL_NAME,
                                   "Enter a target domain.")
            return

        # Add to history
        if domain not in self._history:
            self._history.insert(0, domain)
            self._history = self._history[:10]
            self._domain_combo["values"] = self._history

        # Reset UI
        self._clear(silent=True)
        self._stop_event.clear()
        self._btn_start.config(state="disabled")
        self._btn_stop.config(state="normal")
        self._progress.config(mode="indeterminate")
        self._progress.start(10)
        self._prog_lbl.config(text="Querying CDX…")
        self._set_status(
            f"Querying Wayback CDX API for  {domain}…", CY)
        self._log_msg(
            f"[+] Scan started  ·  domain={domain}  "
            f"subdomains={self._v_subdomains.get()}  "
            f"from={self._v_from.get() or 'any'}  "
            f"to={self._v_to.get() or 'any'}  "
            f"status={self._v_status.get() or 'any'}", GR)
        self._scan_start = datetime.now()

        excl = [e.strip().lower()
                for e in self._v_filter.get().split(",")
                if e.strip()]

        engine = ScanEngine(
            domain        = domain,
            subdomains    = self._v_subdomains.get(),
            exclude_exts  = excl,
            date_from     = self._v_from.get(),
            date_to       = self._v_to.get(),
            filter_status = self._v_status.get(),
            stop_event    = self._stop_event,
            result_q      = self._result_q,
        )
        self._scan_thread = threading.Thread(
            target=engine.run, daemon=True)
        self._scan_thread.start()

    def _stop(self):
        self._stop_event.set()
        self._progress.stop()
        self._set_status("Stopping…", OR)
        self._log_msg("[!] Stop requested.", OR)
        self._btn_stop.config(state="disabled")

    def _clear(self, silent: bool = False):
        self._all_urls.clear()
        self._seen_urls.clear()

        self._url_area.config(state="normal")
        self._url_area.delete("1.0", "end")
        self._url_area.config(state="disabled")

        for item in self._int_tree.get_children():
            self._int_tree.delete(item)

        for k in self._stat:
            self._stat[k].config(text="—")

        self._url_count_lbl.config(text="0 URLs")
        self._progress.stop()
        self._progress["value"] = 0
        self._prog_lbl.config(text="")

        if not silent:
            self._set_status("Cleared.", DM)
            self._log_msg("[*] Cleared.", DM)

    # ═══════════════════════════════════════════════════════════════════════════
    #  ADD ENTRY  (called from queue consumer on main thread)
    # ═══════════════════════════════════════════════════════════════════════════

    def _add_entry(self, entry: dict):
        url = entry["url"]
        if url in self._seen_urls:
            return
        self._seen_urls.add(url)
        self._all_urls.append(entry)

        # URL area
        tag = entry["category"].lower() if entry["category"] else "normal"
        self._url_area.config(state="normal")
        self._url_area.insert("end", url + "\n", tag)
        self._url_area.see("end")
        self._url_area.config(state="disabled")

        # Interesting tree
        if entry["category"] and self._v_highlight.get():
            ts_fmt = self._fmt_ts(entry.get("timestamp", "-"))
            self._int_tree.insert(
                "", "end",
                values=(
                    entry["category"],
                    url,
                    entry["ext"],
                    entry.get("status", "-"),
                    entry.get("mime", "-"),
                    ts_fmt,
                ),
                tags=(entry["category"],))

        # Live count + stats
        n = len(self._all_urls)
        self._url_count_lbl.config(text=f"{_fmt_num(n)} URLs")
        self._refresh_stats()

    def _refresh_stats(self):
        counts: dict[str, int] = defaultdict(int)
        for e in self._all_urls:
            cat = e.get("category", "") or "normal"
            counts[cat] += 1

        self._stat["total"].config(
            text=_fmt_num(len(self._all_urls)))
        self._stat["sensitive"].config(
            text=_fmt_num(counts.get("Sensitive", 0)))
        self._stat["code"].config(
            text=_fmt_num(counts.get("Code", 0)))
        self._stat["docs"].config(
            text=_fmt_num(counts.get("Docs", 0)))
        self._stat["api"].config(
            text=_fmt_num(counts.get("API", 0)))
        self._stat["media"].config(
            text=_fmt_num(counts.get("Media", 0)))

    def _on_done(self, total: int):
        self._progress.stop()
        self._progress["value"] = 100
        self._btn_start.config(state="normal")
        self._btn_stop.config(state="disabled")
        elapsed = (datetime.now() -
                   self._scan_start).total_seconds()
        self._stat["elapsed"].config(text=f"{elapsed:.1f}s")
        stopped = self._stop_event.is_set()
        msg = (f"{'Stopped' if stopped else 'Done'}  ·  "
               f"{_fmt_num(total)} URLs  ·  {elapsed:.1f}s")
        self._set_status(msg, OR if stopped else GR)
        self._log_msg(
            f"[+] Scan {'stopped' if stopped else 'complete'}  "
            f"·  {_fmt_num(total)} URLs  ·  {elapsed:.1f}s", GR)
        self._prog_lbl.config(
            text=f"{'Stopped' if stopped else 'Done'}  "
                 f"·  {_fmt_num(total)} URLs")

    # ═══════════════════════════════════════════════════════════════════════════
    #  SEARCH / FILTER
    # ═══════════════════════════════════════════════════════════════════════════

    def _apply_search(self):
        q   = self._v_search.get().strip().lower()
        cat = self._v_cat_filter.get()

        self._url_area.config(state="normal")
        self._url_area.delete("1.0", "end")

        for entry in self._all_urls:
            url  = entry["url"]
            etag = entry["category"].lower() if entry["category"] else "normal"

            if q and q not in url.lower():
                continue
            if cat != "All" and etag != cat.lower():
                continue

            self._url_area.insert("end", url + "\n", etag)

        self._url_area.config(state="disabled")

    # ═══════════════════════════════════════════════════════════════════════════
    #  TREE SORT
    # ═══════════════════════════════════════════════════════════════════════════

    def _sort_tree(self, col: str):
        items = [(self._int_tree.set(k, col), k)
                 for k in self._int_tree.get_children("")]
        reverse = (self._sort_col == col and not self._sort_rev)
        items.sort(reverse=reverse)
        for idx, (_, k) in enumerate(items):
            self._int_tree.move(k, "", idx)
        self._sort_col = col
        self._sort_rev = reverse

    # ═══════════════════════════════════════════════════════════════════════════
    #  CONTEXT MENU & DOUBLE-CLICK
    # ═══════════════════════════════════════════════════════════════════════════

    def _get_clicked_url(self) -> str:
        try:
            idx = self._url_area.index("@%d,%d" % (
                self._ctx_x, self._ctx_y))
            line = int(idx.split(".")[0])
            text = self._url_area.get(f"{line}.0",
                                       f"{line}.end")
            return text.strip()
        except Exception:
            return ""

    def _show_ctx_menu(self, event):
        self._ctx_x = event.x
        self._ctx_y = event.y
        try:
            self._ctx_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self._ctx_menu.grab_release()

    def _ctx_copy(self):
        url = self._get_clicked_url()
        if url:
            self.clipboard_clear()
            self.clipboard_append(url)
            self._set_status(f"Copied: {url[:60]}…", GR)

    def _ctx_open_browser(self):
        url = self._get_clicked_url()
        if url:
            webbrowser.open(url)

    def _ctx_wayback(self):
        url = self._get_clicked_url()
        if url:
            webbrowser.open(
                f"https://web.archive.org/web/*/{url}")

    def _dbl_click_copy(self, event):
        try:
            idx  = self._url_area.index(f"@{event.x},{event.y}")
            line = int(idx.split(".")[0])
            url  = self._url_area.get(
                f"{line}.0", f"{line}.end").strip()
            if url:
                self.clipboard_clear()
                self.clipboard_append(url)
                self._set_status(
                    f"Copied: {url[:80]}…", GR)
                self._show_detail(url)
        except Exception:
            pass

    def _tree_dbl_click(self, event):
        sel = self._int_tree.selection()
        if not sel:
            return
        vals = self._int_tree.item(sel[0], "values")
        if vals:
            url = vals[1]
            self.clipboard_clear()
            self.clipboard_append(url)
            self._set_status(f"Copied: {url[:60]}…", GR)
            self._show_detail(url)

    # ═══════════════════════════════════════════════════════════════════════════
    #  DETAIL VIEWER
    # ═══════════════════════════════════════════════════════════════════════════

    def _show_detail(self, url: str):
        entry = next(
            (e for e in self._all_urls if e["url"] == url),
            None)
        if not entry:
            return

        self._current_detail_url = url
        ts_fmt = self._fmt_ts(entry.get("timestamp", "-"))

        vals = {
            "URL":         url,
            "Extension":   entry.get("ext",      "-") or "-",
            "Category":    entry.get("category", "-") or "normal",
            "Status Code": entry.get("status",   "-") or "-",
            "MIME Type":   entry.get("mime",      "-") or "-",
            "Timestamp":   ts_fmt,
            "Wayback Link":
                f"https://web.archive.org/web/*/{url}",
        }
        col_map = {
            "Sensitive": RD, "Code": MG,
            "Docs": YL, "API": CY, "Media": BL,
        }
        for field, val in vals.items():
            lbl = self._detail_labels[field]
            col = WH
            if field == "Category":
                col = col_map.get(val, DM)
            elif field == "Status Code":
                col = STATUS_COLORS.get(val[:1] if val else "", WH)
            lbl.config(text=val, fg=col)

    def _open_detail_in_wayback(self):
        if self._current_detail_url:
            webbrowser.open(
                f"https://web.archive.org/web/*/"
                f"{self._current_detail_url}")

    @staticmethod
    def _fmt_ts(raw: str) -> str:
        """YYYYMMDDHHMMSS → YYYY-MM-DD HH:MM:SS"""
        try:
            if raw and len(raw) >= 14:
                return (f"{raw[:4]}-{raw[4:6]}-{raw[6:8]} "
                        f"{raw[8:10]}:{raw[10:12]}:{raw[12:14]}")
            return raw or "-"
        except Exception:
            return raw or "-"

    # ═══════════════════════════════════════════════════════════════════════════
    #  EXPORTS
    # ═══════════════════════════════════════════════════════════════════════════

    def _no_results(self) -> bool:
        if not self._all_urls:
            messagebox.showinfo(TOOL_NAME, "No results to export.")
            return True
        return False

    def _exp_txt(self):
        if self._no_results(): return
        fn = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text", "*.txt")],
            initialfile=f"owayback_{_ts()}.txt")
        if not fn: return
        with open(fn, "w", encoding="utf-8") as f:
            f.write(
                f"{TOOL_NAME} {VERSION}  ·  {DEV}  ·  {SITE}\n"
                f"Domain  : {self._v_domain.get()}\n"
                f"Date    : {datetime.now().isoformat()[:19]}\n"
                f"Total   : {_fmt_num(len(self._all_urls))}\n"
                + "=" * 72 + "\n\n")
            for e in sorted(self._all_urls,
                             key=lambda x: x["url"]):
                f.write(e["url"] + "\n")
        self._set_status(f"TXT → {fn}", GR)
        self._log_msg(f"[+] Exported TXT: {fn}", GR)

    def _exp_csv(self):
        if self._no_results(): return
        fn = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"owayback_{_ts()}.csv")
        if not fn: return
        with open(fn, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["url", "extension", "category",
                         "status", "mime", "timestamp"])
            for e in sorted(self._all_urls,
                             key=lambda x: x["url"]):
                w.writerow([
                    e["url"],
                    e.get("ext",      ""),
                    e.get("category", "normal"),
                    e.get("status",   ""),
                    e.get("mime",     ""),
                    self._fmt_ts(e.get("timestamp", "")),
                ])
        self._set_status(f"CSV → {fn}", GR)
        self._log_msg(f"[+] Exported CSV: {fn}", GR)

    def _exp_json(self):
        if self._no_results(): return
        fn = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
            initialfile=f"owayback_{_ts()}.json")
        if not fn: return
        payload = {
            "tool":     TOOL_NAME,
            "version":  VERSION,
            "dev":      DEV,
            "site":     SITE,
            "exported": datetime.now().isoformat(),
            "domain":   self._v_domain.get(),
            "total":    len(self._all_urls),
            "urls": [
                {
                    "url":       e["url"],
                    "extension": e.get("ext",      ""),
                    "category":  e.get("category", "normal"),
                    "status":    e.get("status",   ""),
                    "mime":      e.get("mime",      ""),
                    "timestamp": self._fmt_ts(
                                     e.get("timestamp", "")),
                }
                for e in sorted(self._all_urls,
                                 key=lambda x: x["url"])
            ],
        }
        with open(fn, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        self._set_status(f"JSON → {fn}", GR)
        self._log_msg(f"[+] Exported JSON: {fn}", GR)

    def _exp_html(self):
        if self._no_results(): return
        fn = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("HTML", "*.html")],
            initialfile=f"owayback_{_ts()}.html")
        if not fn: return

        cat_colors = {
            "Sensitive": "#f85149",
            "Code":      "#c678dd",
            "Docs":      "#e3b341",
            "API":       "#39c5cf",
            "Media":     "#58a6ff",
            "normal":    "#8b949e",
        }

        rows_html = ""
        for e in sorted(self._all_urls, key=lambda x: x["url"]):
            cat = e.get("category", "") or "normal"
            col = cat_colors.get(cat, "#8b949e")
            url = e["url"]
            ext = e.get("ext",    "") or "-"
            sts = e.get("status", "") or "-"
            mim = e.get("mime",   "") or "-"
            tts = self._fmt_ts(e.get("timestamp", "")) or "-"
            wb  = f"https://web.archive.org/web/*/{url}"
            rows_html += (
                f'<tr>'
                f'<td style="color:{col}">{cat}</td>'
                f'<td><a href="{url}" target="_blank" '
                f'style="color:{col}">{url}</a></td>'
                f'<td style="color:{col}">{ext}</td>'
                f'<td>{sts}</td><td>{mim}</td><td>{tts}</td>'
                f'<td><a href="{wb}" target="_blank" '
                f'style="color:#58a6ff">Wayback</a></td>'
                f'</tr>\n'
            )

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{TOOL_NAME} {VERSION} — {self._v_domain.get()}</title>
<style>
  body  {{ background:#0d1117; color:#e6edf3;
           font-family:Consolas,monospace; font-size:13px; margin:0; }}
  header{{ background:#161b22; padding:18px 24px;
           border-bottom:1px solid #30363d; }}
  h1    {{ color:#39c5cf; margin:0; font-size:22px; }}
  .meta {{ color:#8b949e; font-size:11px; margin-top:6px; }}
  .stats{{ display:flex; gap:12px; padding:12px 24px;
           background:#161b22; border-bottom:1px solid #30363d; }}
  .card {{ background:#1c2128; border:1px solid #30363d;
           border-radius:6px; padding:8px 16px; text-align:center; }}
  .card .n{{ font-size:20px; font-weight:bold; }}
  .card .l{{ font-size:10px; color:#8b949e; }}
  table {{ border-collapse:collapse; width:100%;
           margin:0; font-size:12px; }}
  th    {{ background:#1c2128; color:#e3b341; text-align:left;
           padding:8px 12px; border-bottom:1px solid #30363d;
           position:sticky; top:0; }}
  td    {{ padding:5px 12px; border-bottom:1px solid #1c2128;
           word-break:break-all; color:#8b949e; }}
  tr:hover td {{ background:#1c2128; }}
  a     {{ text-decoration:none; }}
  a:hover{{ text-decoration:underline; }}
  .wrap {{ overflow-x:auto; }}
</style>
</head>
<body>
<header>
  <h1>🦉 {TOOL_NAME} {VERSION}</h1>
  <div class="meta">
    Domain: <strong>{self._v_domain.get()}</strong>  ·
    Total: <strong>{_fmt_num(len(self._all_urls))}</strong>  ·
    Generated: {datetime.now().isoformat()[:19]}  ·
    {DEV}  ·  {SITE}
  </div>
</header>
<div class="stats">
"""
        # Stat cards
        counts: dict[str, int] = defaultdict(int)
        for e in self._all_urls:
            counts[e.get("category","") or "normal"] += 1

        for label, key, col in [
            ("TOTAL",     None,        "#e6edf3"),
            ("SENSITIVE", "Sensitive", "#f85149"),
            ("CODE",      "Code",      "#c678dd"),
            ("DOCS",      "Docs",      "#e3b341"),
            ("API",       "API",       "#39c5cf"),
            ("MEDIA",     "Media",     "#58a6ff"),
        ]:
            n = len(self._all_urls) if key is None \
                else counts.get(key, 0)
            html += (
                f'<div class="card">'
                f'<div class="n" style="color:{col}">'
                f'{_fmt_num(n)}</div>'
                f'<div class="l">{label}</div></div>\n'
            )

        html += f"""</div>
<div class="wrap">
<table>
<thead>
<tr>
  <th>Category</th><th>URL</th><th>Ext</th>
  <th>Status</th><th>MIME</th><th>First Seen</th>
  <th>Wayback</th>
</tr>
</thead>
<tbody>
{rows_html}
</tbody>
</table>
</div>
</body>
</html>
"""
        with open(fn, "w", encoding="utf-8") as f:
            f.write(html)
        self._set_status(f"HTML → {fn}", GR)
        self._log_msg(f"[+] Exported HTML: {fn}", GR)

    # ═══════════════════════════════════════════════════════════════════════════
    #  EXIT
    # ═══════════════════════════════════════════════════════════════════════════

    def _safe_exit(self):
        self._stop_event.set()
        self.after(100, self.destroy)


# ═══════════════════════════════════════════════════════════════════════════════
#  MONKEY-PATCH: colour_of helper
# ═══════════════════════════════════════════════════════════════════════════════

def color_of(btn: tk.Button) -> str:
    """Return the foreground colour stored in the button's fg config."""
    try:
        return str(btn.cget("fg"))
    except Exception:
        return WH
