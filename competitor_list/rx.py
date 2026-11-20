"""Send one request to the competitor list receiver (comp_receiver.gs) and return its JSON answer.

    rx({"action": "read_tab", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
    rx({"action": "comp_write", "rows": [{"Shop domain": "example.com", ...}]})

The address is COMP_URL (the competitor spreadsheet's web app) and the shared secret is AUTO_PR_SECRET, both read
from the environment or the macOS keychain (product_research/keys.py). The secret is added to every request.
Apps Script answers a POST with a redirect to the result; urllib follows it.

Network errors and Google's busy answers (HTTP 429/5xx) are retried, up to 5 tries with a growing pause: a write
right after another can wait minutes. A resend is safe, because comp_write adds or updates by "Shop domain".
An answer with "ok": false (wrong secret, unknown tab or action) stops with an error instead of carrying on.
"""
import json, sys, time, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "product_research"))  # keys.py
from keys import secret

TRIES = 5


def rx(body, timeout=360):
    data = json.dumps(dict(body, secret=secret("AUTO_PR_SECRET"))).encode()
    url, action = secret("COMP_URL"), body.get("action")
    for t in range(1, TRIES + 1):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                text = r.read().decode("utf8")
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500 or t == TRIES:
                raise RuntimeError(f"receiver {action}: HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if t == TRIES:
                raise RuntimeError(f"receiver {action}: {e}") from None
        print(f"  receiver {action}: try {t} failed, again in {15 * t} s", file=sys.stderr, flush=True)
        time.sleep(15 * t)
    try:
        out = json.loads(text)
    except ValueError:  # Apps Script sends an HTML page when the script itself fails
        raise RuntimeError(f"receiver {action}: not JSON: {text[:200]!r}") from None
    if out.get("ok") is False:
        raise RuntimeError(f"receiver {action}: {out.get('error')}")
    return out


if __name__ == "__main__":  # python3 competitor_list/rx.py            -> ping
    print(json.dumps(rx({"action": sys.argv[1] if len(sys.argv) > 1 else "ping"}), ensure_ascii=False)[:2000])
