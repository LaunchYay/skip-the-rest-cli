"""Asks the public API of https://skiptherest.com, which needs no key."""
import json
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://skiptherest.com"
KEEP = 6 * 60 * 60  # seconds an answer is kept, so that a sheet full of formulas asks once
KEEP_FAULT = 30     # seconds a fault is kept, so that a broken line isn't tried for every cell
_kept = {}


def _get(url, ctx):
    request = urllib.request.Request(url, headers={
        "Accept": "application/json", "User-Agent": "skip-the-rest-calc/1.0 (+https://skiptherest.com)"})
    try:
        with urllib.request.urlopen(request, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except urllib.error.URLError as e:
        if ctx is None or not isinstance(e.reason, ssl.SSLError):
            raise
        return 200, _office_get(url, ctx)


def _office_get(url, ctx):
    """The office's own way to the web, for a bundled Python that has no list of certificates."""
    files = ctx.ServiceManager.createInstanceWithContext("com.sun.star.ucb.SimpleFileAccess", ctx)
    stream = files.openFileRead(url)
    data = b""
    try:
        while True:
            n, part = stream.readBytes(None, 65536)
            data += part.value
            if n < 65536:
                return data
    finally:
        stream.closeInput()


def _ask(tool, people, ctx):
    url = SITE + "/api/cost?" + urllib.parse.urlencode({"tool": tool, "people": people})
    now = time.time()
    if url in _kept and _kept[url][0] > now:
        return _kept[url][1]
    try:
        code, body = _get(url, ctx)
        if code == 429:
            answer = {"error": "Many questions at once. Try again in a minute."}
        else:
            answer = json.loads(body.decode("utf-8"))
        fault = code >= 500 or code == 429
    except Exception:
        answer, fault = {"error": "skiptherest.com can't be reached. Try again later."}, True
    if not fault and (answer.get("error") or not answer.get("name")):
        answer = {"error": "Skip The Rest doesn't have \u201c%s\u201d. The tools it has: %s/kinds" % (tool, SITE)}
    _kept[url] = (now + (KEEP_FAULT if fault else KEEP), answer)
    return answer


def _slug(name):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", str(name).lower()))


def _people(value):
    if value is None or value == "":
        return 1
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return int(n) if 1 <= n <= 100000 and n == int(n) else None


def _look(tool, people, ctx):
    if tool is None or str(tool).strip() == "":
        return ""
    n = _people(people)
    if n is None:
        return "The number of people must be a whole number from 1 up."
    slug = _slug(tool)
    if not slug:
        return "Give the name of a tool."
    answer = _ask(slug, n, ctx)
    return answer["error"] if answer.get("error") else answer


def _a_month(costs):
    """A number only when the maker asks a plain amount a month, or nothing at all."""
    says = costs.get("says")
    if not says:
        return "no price found"
    if says == "free":
        return 0.0
    month = costs.get("a_month")
    if isinstance(month, (int, float)) and " and " not in says \
            and re.match(r"^[A-Z]{0,3}[^a-z\d]{0,2}[\d.,]+ a month", says):
        return float(month)
    return says


def cost(tool, people, ctx=None):
    answer = _look(tool, people, ctx)
    return answer if isinstance(answer, str) else _a_month(answer.get("costs") or {})


def info(tool, people, what, ctx=None):
    answer = _look(tool, people, ctx)
    if isinstance(answer, str):
        return answer
    costs = answer.get("costs") or {}
    seen = (costs.get("seen_at") or [{}])[0]
    parts = {
        "name": answer.get("name"), "plan": costs.get("plan"),
        "currency": (costs.get("currency") or "").upper(), "words": costs.get("says"),
        "maker": seen.get("page"), "seen": seen.get("seen"), "page": answer.get("page"),
    }
    key = str(what or "plan").strip().lower()
    if key not in parts:
        return "Ask for one of: " + ", ".join(parts)
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(parts[key] or ""))
