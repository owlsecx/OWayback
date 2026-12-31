from __future__ import annotations

import argparse
import atexit
import csv
import difflib
import html
import io
import json
import os
import platform
import queue
import re
import signal
import sys
import threading
import time
import webbrowser
from collections import Counter
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import quote, urljoin, urlparse, urlsplit


try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox, filedialog
except ImportError:                 # the terminal commands work without it
    tk = ttk = scrolledtext = messagebox = filedialog = None

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
