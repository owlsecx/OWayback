

#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════════════════════
#
#   ██████╗ ██╗    ██╗ █████╗ ██╗   ██╗██████╗  █████╗  ██████╗██╗  ██╗
#  ██╔═══██╗██║    ██║██╔══██╗╚██╗ ██╔╝██╔══██╗██╔══██╗██╔════╝██║ ██╔╝
#  ██║   ██║██║ █╗ ██║███████║ ╚████╔╝ ██████╔╝███████║██║     █████╔╝
#  ██║   ██║██║███╗██║██╔══██║  ╚██╔╝  ██╔══██╗██╔══██║██║     ██╔═██╗
#  ╚██████╔╝╚███╔███╔╝██║  ██║   ██║   ██████╔╝██║  ██║╚██████╗██║  ██╗
#   ╚═════╝  ╚══╝╚══╝ ╚═╝  ╚═╝   ╚═╝   ╚═════╝ ╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝
#
# ─── Tool      : OWayback — Wayback Machine Archive Scanner            ────────
# ─── Suite     : ORecon  ·  Part of OwlSec Reconnaissance Framework    ────────
# ─── Developer : khaled.s.haddad                                        ────────
# ─── Website   : owlsec.org                                             ────────
# ─── Version   : v1.0  (Professional Edition)                           ────────
# ─── Platform  : Linux / Debian-based OS                                ────────
# ─── Year      : 2026                                                   ────────
# ═══════════════════════════════════════════════════════════════════════════════
#
#  FEATURES:
#   ► CDX API multi-page pagination  (handles 100k+ results)
#   ► HTTPS support  ·  retry logic  ·  timeout control
#   ► Deduplication via URL normalisation
#   ► Date-range filtering  (from / to)
#   ► Status-code filtering  (e.g. 200, 301, 404)
#   ► MIME-type column  (text/html, application/json …)
#   ► Timestamp of first/last snapshot
#   ► Copy-to-clipboard on double-click
#   ► Column sorting in Interesting-Files tree
#   ► Export to TXT · CSV · JSON · HTML report
#   ► Dark cybersec UI with animated progress & live counters
#   ► Keyboard shortcuts  (Ctrl+S start, Ctrl+X stop, Ctrl+C clear)
#   ► Right-click context menu on URL list
#   ► Session history (last 10 scanned domains)
#
#  REQUIRES:
#   pip install requests
#
#  ⚠  AUTHORISED SECURITY TESTING USE ONLY
#
# ═══════════════════════════════════════════════════════════════════════════════

from __future__ import annotations

import csv
import json
import math
import os
import platform
import queue
import threading
import time
import webbrowser
from collections import defaultdict
from datetime import datetime
from typing import Any
from urllib.parse import urlparse, urlencode

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    import subprocess, sys
    subprocess.check_call([sys.executable, "-m", "pip", "install",
                           "requests", "--quiet"])
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
