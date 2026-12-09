"""Tell Bing (and the other IndexNow search engines) which pages changed.

    python3 _build/indexnow.py BEFORE..HEAD   # pages changed in those commits
    python3 _build/indexnow.py --all          # every page in sitemap.xml
    python3 _build/indexnow.py --dry-run ...  # list the URLs, send nothing

Run it after the push is live on retirology.app (the engines fetch the key
file to check the request is ours). _build/release.sh does this on its own;
after any other push of page changes, run it with the range that was pushed.

IndexNow (indexnow.org) is a free protocol: one POST with the changed URLs
and the site's key, which is the <32 hex>.txt file at the site root holding
that same key. Bing, Yandex, Seznam, Naver and Yep use it; Google doesn't
(it reads the sitemap). Only public page URLs are sent. Standard library only.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parents[1]
HOST = "retirology.app"
SITE = f"https://{HOST}/"
ENDPOINT = "https://api.indexnow.org/indexnow"


def key() -> str:
    keys = [p for p in SITE_DIR.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", p.name)]
    if len(keys) != 1:
        sys.exit(f"expected one <32 hex>.txt key file at the site root, found {len(keys)}")
    k = keys[0].read_text().strip()
    if k != keys[0].stem:
        sys.exit(f"{keys[0].name} must contain exactly its own name")
    return k


def url_for(path: str) -> str | None:
    """The public URL of a published file, or None for files that aren't pages."""
    if not path.endswith(".html") or path.startswith(("_build/", ".")) or path == "404.html":
        return None
    if path == "index.html":
        return SITE
    if path.endswith("/index.html"):
        return SITE + path[: -len("index.html")]
    return SITE + path


def changed(rng: str) -> list[str]:
    out = subprocess.run(["git", "-C", str(SITE_DIR), "diff", "--name-only", "--diff-filter=AM", rng],
                         capture_output=True, text=True, check=True).stdout
    return sorted({u for p in out.split() if (u := url_for(p))})


def sitemap() -> list[str]:
    return re.findall(r"<loc>(.*?)</loc>", (SITE_DIR / "sitemap.xml").read_text())


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv
    if args == ["--all"]:
        urls = sitemap()
    elif len(args) == 1:
        urls = changed(args[0])
    else:
        print(__doc__)
        return 2
    if not urls:
        print("IndexNow: no page changes to report.")
        return 0
    k = key()
    print(f"IndexNow: {len(urls)} URL(s)" + (" (dry run, nothing sent)" if dry else ""))
    for u in urls:
        print("  " + u)
    if dry:
        return 0
    body = json.dumps({"host": HOST, "key": k, "keyLocation": f"{SITE}{k}.txt", "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: accepted (HTTP {r.status})")
            return 0
    except urllib.error.HTTPError as e:
        # 403: key file not live yet (or wrong); 422: a URL isn't on this host.
        print(f"IndexNow: HTTP {e.code} {e.reason} {e.read().decode(errors='replace')[:300]}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
