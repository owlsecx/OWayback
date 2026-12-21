

from __future__ import annotations

# ═══════════════════════════════════════════════════════════════════════════════
#  CONSTANTS & METADATA
# ═══════════════════════════════════════════════════════════════════════════════

TOOL_NAME = "OWayback"
VERSION   = "v1.0"
DEV       = "khaled.s.haddad"
SITE      = "owlsec.org"
YEAR      = "2026"
CATEGORY  = "ORecon"

CDX_API        = "https://web.archive.org/cdx/search/cdx"
CDX_PAGE_SIZE  = 50_000          # rows per CDX page
MAX_RETRIES    = 3
REQUEST_TIMEOUT= 90              # seconds per request

DEFAULT_EXCLUDE = ".js,.css,.png,.jpg,.jpeg,.gif,.ico,.woff,.woff2,.ttf,.svg,.mp4,.mp3,.webp"

INTERESTING_EXTS: dict[str, list[str]] = {
    "Sensitive": [".sql", ".bak", ".backup", ".db", ".sqlite", ".sqlite3",
                  ".env", ".env.local", ".config", ".conf", ".cfg",
                  ".pem", ".key", ".crt", ".cer", ".p12", ".pfx",
                  ".log", ".zip", ".tar", ".gz", ".tgz", ".7z", ".rar",
                  ".htpasswd", ".htaccess", ".secret", ".passwd"],
    "Code":      [".php", ".php3", ".php4", ".php5", ".phtml",
                  ".asp", ".aspx", ".ashx", ".asmx",
                  ".jsp", ".jspx", ".do", ".action",
                  ".py", ".rb", ".sh", ".bash", ".pl", ".cgi",
                  ".go", ".ts", ".lua", ".groovy"],
    "Docs":      [".pdf", ".doc", ".docx", ".xls", ".xlsx",
                  ".ppt", ".pptx", ".odt", ".ods", ".odp",
                  ".txt", ".csv", ".rtf", ".md"],
    "API":       [".json", ".xml", ".yaml", ".yml",
                  ".wsdl", ".graphql", ".proto", ".rss", ".atom"],
    "Media":     [".swf", ".flv", ".avi", ".mov", ".wmv"],
}

STATUS_COLORS: dict[str, str] = {
    "2": "#3fb950",   # 2xx  green
    "3": "#e3b341",   # 3xx  yellow
    "4": "#f85149",   # 4xx  red
    "5": "#c678dd",   # 5xx  magenta
}
