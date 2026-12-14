"""Extract one YouTube URL from a workflow input or an issue body.

Used by the free mobile-friendly clip workflow. The issue body is untrusted
text, so only a literal http(s) URL on a YouTube host is accepted and the
result is written through GITHUB_OUTPUT rather than interpolated into shell.
"""

import os
import re
import sys
from urllib.parse import urlparse

ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
}

URL_RE = re.compile(r"https?://[^\s<>\"'`]+", re.IGNORECASE)


def main() -> int:
    raw = (os.environ.get("INPUT_URL") or "").strip()
    if not raw:
        match = URL_RE.search(os.environ.get("ISSUE_BODY") or "")
        if not match:
            print("::error::No URL found. Paste a YouTube watch or Shorts link.")
            return 1
        raw = match.group(0)

    raw = raw.strip().rstrip(".,;)")
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
        print("::error::Only YouTube links are allowed (youtube.com or youtu.be).")
        return 1

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write("url<<__OPENSHORTS_URL__\n")
            handle.write(raw + "\n")
            handle.write("__OPENSHORTS_URL__\n")
    else:
        print(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
