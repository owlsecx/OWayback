<h1 align="center">🦉 OWayback</h1>

<p align="center"><b>Wayback Machine Archive Scanner</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000" alt="Platform Linux"/>
  <img src="https://img.shields.io/badge/Category-ORecon-0a0a0a?style=flat-square&labelColor=b30000" alt="Category ORecon"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000" alt="License GPL-3.0-only"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000" alt="Python 3.8+"/>
  <img src="https://img.shields.io/badge/Version-1.0-0a0a0a?style=flat-square&labelColor=b30000" alt="Version 1.0"/>
</p>

<p align="center"><a href="https://owlsec.org"><b>owlsec.org</b></a></p>

---

> ⚠️ **AUTHORISED USE ONLY** — Use only on systems you own or have explicit written permission to test. Unauthorised use is illegal.

## 📌 Overview

OWayback is a historical web-intelligence tool that queries the Internet Archive's Wayback Machine to recover a target's historical URLs, snapshots and content changes. It enumerates archived endpoints, surfaces old paths and parameters, and helps reconstruct a site's past attack surface. It runs as a desktop application for authorized OSINT and reconnaissance.

---

## ✨ Features

- Wayback Machine queries for a domain's archived URLs and snapshots
- Recovery of historical paths, parameters and endpoints
- Timeline view of content changes across snapshots
- Filtering of archived results by type and date
- Export of recovered URLs for further analysis
- Desktop UI in the OWLSec theme with an offline --self-test

---

## ⚙️ Requirements

- **Linux** with a desktop session (GUI); `--self-test` needs no display
- **Python 3.8+** with `tkinter` (on some distributions install the `python3-tk` package) and `requests`

## 📥 Install

```bash
git clone https://github.com/owlsecx/OWayback.git
cd OWayback
pip install .          # installs the `OWayback` command
# or run it without installing:
python3 -m owayback
```

## 🚀 Usage

```bash
OWayback
OWayback --self-test
OWayback --help

# without installing:
python3 -m owayback --help
```

## 🗂️ Project layout

A Python package (`owayback/`): `constants_meta`, `deps`, `engine`, `entry_point`, `gui`, `session`, `ui`, `url_helpers`.

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/OWayback/issues).

See [TRUST.md](https://github.com/owlsecx/owl-os/blob/main/TRUST.md) for release verification and licensing information.

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC — [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
