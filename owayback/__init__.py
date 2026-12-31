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
# ─── Version   : 2.0.0  (Professional Edition)                           ────────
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
#   ► Timestamp of the first snapshot
#   ► Copy-to-clipboard on double-click
#   ► Column sorting in Interesting-Files tree
#   ► Export to TXT · CSV · JSON · HTML report
#   ► Dark cybersec UI with animated progress & live counters
#   ► Keyboard shortcuts  (Ctrl+S start, Esc stop, Ctrl+L clear)
#   ► Right-click context menu on URL list
#   ► Session history (last 10 scanned domains)
#   ► Snapshots of one page, and a comparison of two of them
#   ► Everything also from the terminal
#
#  REQUIRES:
#   pip install requests
#
#  ⚠  AUTHORISED SECURITY TESTING USE ONLY
#
# ═══════════════════════════════════════════════════════════════════════════════

from .entry_point import main
