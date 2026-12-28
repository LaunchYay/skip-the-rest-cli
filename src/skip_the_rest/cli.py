"""The command `skip-the-rest`. It asks the public API of skiptherest.com, which needs no key.

Only the standard library is used. What the API sends back is text from the web: it is
printed, never run, and control characters are taken out first.
"""
import argparse
import json
import os
import re
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request

from . import __version__

SITE = os.environ.get("SKIP_THE_REST_URL", "https://skiptherest.com").rstrip("/")


class Problem(Exception):
    pass


def ask(path, **params):
    """One question to the API, the answer as a dict."""
    query = urllib.parse.urlencode(
        {k: v for k, v in params.items() if v not in (None, "", [])}, doseq=True)
    url = f"{SITE}/api/{path}" + (f"?{query}" if query else "")
    request = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": f"skip-the-rest-cli/{__version__}"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            data = json.load(answer)
    except urllib.error.HTTPError as error:
        try:
            data = json.loads(error.read().decode("utf-8", "replace"))
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        if error.code == 429:
            raise Problem("Too many questions in one minute. Wait a moment and ask again.")
        raise Problem(message(data) or f"{SITE} answered with an error ({error.code}).")
    except (urllib.error.URLError, OSError) as error:
        reason = getattr(error, "reason", error)
        raise Problem(f"Couldn't reach {SITE}: {reason}")
    except ValueError:
        raise Problem(f"{SITE} sent an answer that isn't JSON.")
    if isinstance(data, dict) and data.get("error"):
        raise Problem(message(data))
    return data


def message(data):
    error = data.get("error") or data.get("message") or ""
    if isinstance(error, dict):
        error = error.get("message") or json.dumps(error)
    more = data.get("did_you_mean") or data.get("nearest")
    if more:
        names = [m.get("tool") or m.get("name") or "" if isinstance(m, dict) else str(m) for m in more]
        error += " Did you mean: " + ", ".join(n for n in names if n) + "?"
    # The API's own hint speaks of a tool for assistants that this command doesn't have.
    error = re.sub(r"\bsubmit takes one that is missing\b[^.]*\.",
                   f"Its maker can hand it in at {SITE}/for-makers.", str(error))
    return clean(error)


def clean(text):
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", str(text or ""))


def slug(name):
    """'Acuity Scheduling' and 'acuity-scheduling' both work."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def out(text="", indent=0):
    text = clean(text)
    if not text:
        print()
        return
    width = min(100, os.get_terminal_size().columns) if sys.stdout.isatty() else 100
    pad = " " * indent
    print(textwrap.fill(text, width=max(width, 40), initial_indent=pad, subsequent_indent=pad,
                        break_long_words=False, break_on_hyphens=False))


def sources(costs, indent=2):
    done = set()
    for s in costs.get("seen_at") or []:
        key = (s.get("page"), s.get("seen"))
        if s.get("page") and key not in done:
            done.add(key)
            out(f"price from {s['page']}, seen {s.get('seen', 'on an unknown day')}", indent)


def say_find(d):
    for key in ("says", "answer"):
        if d.get(key):
            out(d[key])
    for t in d.get("first") or []:
        out()
        out(t.get("name") or t.get("tool"))
        if t.get("is"):
            out(t["is"], 2)
        costs = t.get("costs")
        if isinstance(costs, dict):
            who = str(d.get("for") or "you").split(",")[0]
            out(f"{costs.get('says', 'no price found')} for {who}"
                + (f", plan: {costs['plan']}" if costs.get("plan") else ""), 2)
            sources(costs)
        if t.get("page"):
            out(t["page"], 2)
    if not d.get("first") and d.get("kinds"):
        out()
        say_kinds(d)
    rest = d.get("others_that_fit") or []
    if rest:
        out()
        out("Also fit:")
        for t in rest:
            out(f"{t.get('name') or t.get('tool')}: {t.get('costs') or 'no price found'}", 2)
    if d.get("page"):
        out()
        out(f"All of it: {d['page']}")


def say_cost(d):
    costs = d.get("costs") or {}
    out(f"{d.get('name')} for {d.get('for', 'you')}: {costs.get('says', 'no price found')}")
    for part in d.get("sum") or []:
        if part.get("says"):
            out(part["says"], 2)
    sources(costs)
    others = d.get("with_more_or_less") or []
    if others:
        out()
        for o in others:
            out(f"{o.get('for')}: {o.get('costs')}" + (f" ({o['plan']})" if o.get("plan") else ""), 2)
    if d.get("page"):
        out()
        out(d["page"])


def say_compare(d):
    if d.get("for"):
        out(f"For {d['for']}")
    for t in d.get("tools") or []:
        costs = t.get("costs") or {}
        out()
        out(f"{t.get('name')}: {costs.get('says', 'no price found')}"
            + (f" ({costs['plan']})" if costs.get("plan") else ""))
        for label, key in (("Take it if", "take_it_if"), ("Leave it if", "leave_it_if")):
            for line in t.get(key) or []:
                out(f"{label} {line}", 2)
        sources(costs)
    if d.get("page"):
        out()
        out(d["page"])


def say_tool(d):
    out(d.get("name"))
    if d.get("is"):
        out(d["is"], 2)
    if d.get("verdict"):
        out()
        out(d["verdict"])
    for label, key in (("Take it if", "take_it_if"), ("Leave it if", "leave_it_if")):
        if d.get(key):
            out()
            out(label)
            for line in d[key]:
                out(f"- {line}", 2)
    if d.get("plans"):
        out()
        out("Plans")
        for p in d["plans"]:
            out(f"{p.get('name')}: {p.get('costs')}" + (f", seen {p['seen']}" if p.get("seen") else ""), 2)
    if d.get("page"):
        out()
        out(d["page"])


def say_kinds(d):
    for k in d.get("kinds") or []:
        out(f"{k.get('kind')}: {k.get('is', '')}")


def say_changed(d):
    changes = d.get("changes") or []
    if not changes:
        out(f"No changes on record from {d.get('since')} on.")
    for c in changes:
        out(c.get("says") or json.dumps(c, ensure_ascii=False))


def number(text):
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError("give a number of people from 1 up")
    return n


def parser():
    p = argparse.ArgumentParser(
        prog="skip-the-rest",
        description="Which online software fits your team, and what it costs for exactly so many people. "
                    "Each price comes with the maker's own page and the day it was last seen there.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--json", action="store_true", help="print the whole answer as JSON")
    team = argparse.ArgumentParser(add_help=False)
    team.add_argument("-n", "--people", type=number, help="how many people will use it")
    team.add_argument("--pay", choices=["month", "year"], help="pay by the month or for a year at once")
    sub = p.add_subparsers(dest="what", required=True, metavar="COMMAND")

    c = sub.add_parser("find", parents=[shared, team], help="what fits: say the work, the people, the budget")
    c.add_argument("words", nargs="+", help='for example: invoicing for 4 people')
    c.add_argument("--under", type=float, help="what it may cost at most")
    c.add_argument("--money", choices=["usd", "eur", "gbp"], help="the money of --under")
    c.add_argument("--per", choices=["month", "year"], help="the time of --under")

    c = sub.add_parser("cost", parents=[shared, team], help="what one tool costs for your team")
    c.add_argument("tool", nargs="+")

    c = sub.add_parser("compare", parents=[shared, team], help="two to four tools beside each other")
    c.add_argument("tools", nargs="+", metavar="tool")

    c = sub.add_parser("tool", parents=[shared], help="all about one tool")
    c.add_argument("tool", nargs="+")

    sub.add_parser("kinds", parents=[shared], help="the kinds of software that can be asked for")

    c = sub.add_parser("changed", parents=[shared], help="prices and facts that changed")
    c.add_argument("--since", help="a day, as 2027-01-31")
    return p


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    try:
        if a.what == "find":
            d, say = ask("find", words=" ".join(a.words), people=a.people, pay=a.pay,
                         under=a.under, money=a.money, per=a.per), say_find
        elif a.what == "cost":
            d, say = ask("cost", tool=slug(" ".join(a.tool)), people=a.people, pay=a.pay), say_cost
        elif a.what == "compare":
            if not 2 <= len(a.tools) <= 4:
                p.error("compare takes two to four tools; put a name of several words in quotes")
            d, say = ask("compare", tools=",".join(slug(t) for t in a.tools), people=a.people, pay=a.pay), say_compare
        elif a.what == "tool":
            d, say = ask("tool", tool=slug(" ".join(a.tool))), say_tool
        elif a.what == "kinds":
            d, say = ask("kinds"), say_kinds
        else:
            d, say = ask("changed", since=a.since), say_changed
        if a.json:
            print(json.dumps(d, ensure_ascii=False, indent=2))
        else:
            say(d)
    except Problem as problem:
        print(clean(problem), file=sys.stderr)
        return 1
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except KeyboardInterrupt:
        return 130
    return 0
