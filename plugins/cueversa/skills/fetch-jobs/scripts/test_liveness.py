#!/usr/bin/env python3
"""Regression cases for liveness.py. Run: python3 test_liveness.py

Cases 1 and 2 are the Wiz failure that motivated the file: a role scored 7.7 with
both apply links dead, one a 404 and one a Greenhouse board that answered
"job board no longer active".
"""
import sys
from datetime import datetime, timezone, timedelta
from liveness import check

NOW = datetime(2026, 9, 17, tzinfo=timezone.utc)
RECENT = (NOW - timedelta(days=5)).strftime("%Y-%m-%d")
OLD = (NOW - timedelta(days=95)).strftime("%Y-%m-%d")
PAST = (NOW - timedelta(days=2)).strftime("%Y-%m-%d")

LIVE_LD = """<html><head><script type="application/ld+json">
{"@context":"https://schema.org","@type":"JobPosting","title":"Solutions Engineer",
 "datePosted":"%s","validThrough":"2026-12-01"}
</script></head><body><h1>Solutions Engineer</h1>
<p>You will run technical discovery.</p><button>Apply for this job</button></body></html>""" % RECENT

OLD_LD = LIVE_LD.replace(RECENT, OLD)

EXPIRED_LD = """<html><head><script type="application/ld+json">
{"@type":"JobPosting","title":"SE","datePosted":"%s","validThrough":"%s"}
</script></head><body><button>Apply now</button></body></html>""" % (OLD, PAST)

CLOSED = """<html><body><h1>Solutions Engineer</h1>
<p>We are no longer accepting applications for this position.</p></body></html>"""

# The false-positive guard: a live page whose JavaScript contains a closed string.
JS_DECOY = """<html><head><script>
var msgs = {closed: "This job is no longer available"};
</script><script type="application/ld+json">
{"@type":"JobPosting","datePosted":"%s"}
</script></head><body><h1>Forward Deployed Engineer</h1>
<button>Submit application</button></body></html>""" % RECENT

NO_SIGNAL = "<html><body><h1>Some role</h1><p>A description with no dates.</p></body></html>"

APPLY_ONLY = """<html><body><h1>Sales Engineer</h1>
<p>Attach CV to apply.</p><form><input type="file"></form>
<button>Submit your application</button></body></html>"""

CASES = [
    ("Wiz case A: apply URL 404s",
     dict(url="https://www.wiz.io/careers/job/4704417006", html="<html><body>Page does not exist</body></html>", status=404),
     "dead"),
    ("Wiz case B: Greenhouse redirects to a dead board index",
     dict(url="https://boards.greenhouse.io/wiz/jobs/4704417006",
          final_url="https://boards.greenhouse.io/wiz", html=LIVE_LD, status=200),
     "dead"),
    ("live posting with a recent datePosted and an apply button",
     dict(url="https://jobs.ashbyhq.com/acme/abc-123", html=LIVE_LD, status=200),
     "live"),
    ("posting older than the window is stale, not dead",
     dict(url="https://jobs.ashbyhq.com/acme/abc-123", html=OLD_LD, status=200),
     "stale"),
    ("validThrough in the past is dead even with an apply button",
     dict(url="https://jobs.lever.co/acme/uuid-1", html=EXPIRED_LD, status=200),
     "dead"),
    ("closed phrase in visible text",
     dict(url="https://jobs.lever.co/acme/uuid-2", html=CLOSED, status=200),
     "dead"),
    ("closed phrase only inside JavaScript must not kill a live page",
     dict(url="https://jobs.ashbyhq.com/acme/xyz-9", html=JS_DECOY, status=200),
     "live"),
    ("no dates, no apply path, no closed marker: unknown, never assumed live",
     dict(url="https://example.com/careers/role", html=NO_SIGNAL, status=200),
     "unknown"),
    ("no published date but a real apply form is live",
     dict(url="https://example.com/careers/role", html=APPLY_ONLY, status=200),
     "live"),
    ("aggregator re-host is refused before it costs a fetch",
     dict(url="https://uk.indeed.com/viewjob?jk=abc", html=LIVE_LD, status=200),
     "dead"),
    ("bare Lever company root is a board index",
     dict(url="https://jobs.lever.co/acme", html=LIVE_LD, status=200),
     "dead"),
    ("server error is unknown, not dead: do not discard a role on a blip",
     dict(url="https://jobs.ashbyhq.com/acme/abc-123", html="", status=503),
     "unknown"),
]


def main():
    failures = 0
    for name, kwargs, expected in CASES:
        got = check(now=NOW, max_age_days=30, **kwargs)
        ok = got["verdict"] == expected
        failures += not ok
        print("%s %s -> %s (%s)" % ("PASS" if ok else "FAIL", name, got["verdict"],
                                    "; ".join(got["reasons"])))
    print("\n%d case(s) failed" % failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
