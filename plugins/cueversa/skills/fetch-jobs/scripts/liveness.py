#!/usr/bin/env python3
"""Prove a job listing is live from the page itself.

Web search is the richest source of company career pages and the richest source
of dead ones. Search indexes keep a listing long after it is pulled, aggregators
re-host postings that closed months ago, and a search result's date is the date
the crawler saw the page, not the date the role was posted. Trusting either is
how a run spends its budget applying to roles that no longer exist.

Observed on this board: a Wiz role scored 7.7 and both apply links were dead, one
a 404 and one a Greenhouse board that answered "job board no longer active".

So liveness is decided from the fetched page, never from a search result. Nothing
here needs the network: fetch the page with whatever tool the run already uses,
then hand the URL, final URL, status and HTML to `check`.

Usage
-----
    from liveness import check
    verdict = check(url, html, final_url=..., status=200, max_age_days=30)

    echo '{"url": "...", "html": "...", "status": 200}' | python3 liveness.py
"""

import json
import re
import sys
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit

# Phrases an ATS or careers page shows once a listing is closed. Matched against
# visible text only, with scripts and styles stripped first, because these
# strings also live in the JavaScript of pages whose listing is perfectly alive.
CLOSED_PHRASES = [
    "no longer accepting application",
    "no longer accepting new application",
    "we are no longer accepting",
    "this position has been filled",
    "this role has been filled",
    "position is closed",
    "this position is no longer",
    "this job is no longer available",
    "this job has expired",
    "job posting has expired",
    "this listing has expired",
    "applications are closed",
    "application deadline has passed",
    "job board is no longer active",
    "no longer active",
    "this opening has been closed",
    "we've stopped accepting applications",
    "we have stopped accepting applications",
    "role is no longer open",
    "posting has been removed",
    "page does not exist",
    "job not found",
    "position not found",
]

# Text that means a live application path exists on the page.
APPLY_MARKERS = [
    "apply for this job", "apply now", "submit application", "apply to this",
    "application form", "submit your application", "attach resume",
    "attach cv", "upload resume", "upload cv", "start your application",
    "apply for this position", "i'm interested", "im interested",
]

# Hosts that re-host other boards' postings. They are the main source of stale
# results and they duplicate listings already sourced elsewhere, so a run drops
# them at the query stage rather than spending a fetch proving them dead.
AGGREGATOR_HOSTS = {
    "indeed.com", "uk.indeed.com", "talent.com", "jobrapido.com", "trabajo.org",
    "neuvoo.com", "jooble.org", "adzuna.co.uk", "adzuna.com", "glassdoor.com",
    "glassdoor.co.uk", "ziprecruiter.com", "simplyhired.com", "careerjet.com",
    "jobsora.com", "whatjobs.com", "learn4good.com", "jobleads.com",
    "resume-library.com", "totaljobs.com", "cv-library.co.uk", "reed.co.uk",
    "monster.com", "monster.co.uk", "snagajob.com", "lensa.com", "jobcase.com",
}

# ATS hosts whose listing URLs carry a per-job identifier. A URL on one of these
# hosts that has no job segment left is a board index, which is what a pulled
# listing redirects to.
ATS_HOSTS = {
    "boards.greenhouse.io", "job-boards.greenhouse.io", "jobs.ashbyhq.com",
    "jobs.lever.co", "apply.workable.com", "careers.smartrecruiters.com",
    "jobs.workable.com", "boards.eu.greenhouse.io", "jobs.jobvite.com",
    "recruiting.paylocity.com", "breezy.hr", "teamtailor.com",
}

_SCRIPTS = re.compile(r"<(script|style|noscript)\b.*?</\1>", re.I | re.S)
_TAGS = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
_JSONLD = re.compile(
    r'<script[^>]+type\s*=\s*["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.I | re.S,
)


def host_of(url):
    h = (urlsplit(str(url or "")).netloc or "").lower()
    return h[4:] if h.startswith("www.") else h


def is_aggregator(url):
    """True when the URL is on a re-hosting aggregator."""
    h = host_of(url)
    return any(h == a or h.endswith("." + a) for a in AGGREGATOR_HOSTS)


def visible_text(html):
    """Page text with scripts and styles removed, lowercased and collapsed."""
    if not html:
        return ""
    stripped = _SCRIPTS.sub(" ", str(html))
    stripped = _TAGS.sub(" ", stripped)
    return _WS.sub(" ", stripped).lower()


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def job_posting_ld(html):
    """The first schema.org JobPosting object embedded in the page, if any."""
    for raw in _JSONLD.findall(str(html or "")):
        try:
            data = json.loads(raw.strip())
        except (ValueError, TypeError):
            continue
        for node in _walk(data):
            t = node.get("@type")
            types = t if isinstance(t, list) else [t]
            if any(str(x).lower() == "jobposting" for x in types if x):
                return node
    return None


def _parse_date(value):
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d", "%Y/%m/%d", "%d %B %Y", "%B %d, %Y"):
        try:
            dt = datetime.fromisoformat(text) if fmt is None else datetime.strptime(text, fmt)
        except ValueError:
            continue
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return None


def looks_like_board_index(url):
    """True when an ATS URL has no per-job segment left.

    A pulled listing on Greenhouse, Ashby or Lever redirects to the company's
    board root. That redirect is the clearest dead signal these boards give, and
    it returns HTTP 200, so status alone never catches it.
    """
    parts = urlsplit(str(url or ""))
    h = host_of(url)
    if not any(h == a or h.endswith("." + a) for a in ATS_HOSTS):
        return False
    segments = [s for s in (parts.path or "").split("/") if s]
    if not segments:
        return True
    if segments[-1].lower() in {"jobs", "careers", "openings", "board", "search"}:
        return True
    # boards.greenhouse.io/<company> and jobs.lever.co/<company> are indexes;
    # a real listing adds /jobs/<id> or /<uuid>.
    return len(segments) == 1


def check(url, html, final_url=None, status=200, max_age_days=30, now=None):
    """Classify a listing as live, stale, dead or unknown.

    Returns a dict with `verdict`, `reasons`, and whatever dates were found.

    - `dead`    do not card, do not pack, do not submit
    - `stale`   card it, never auto-submit; the posting is older than the window
    - `unknown` no liveness evidence on the page; card it flagged, never
                auto-submit. Silence is not proof of life
    - `live`    proceed
    """
    now = now or datetime.now(timezone.utc)
    final = final_url or url
    reasons = []

    if is_aggregator(final):
        return {"verdict": "dead", "reasons": ["aggregator re-host, not a source of truth"],
                "date_posted": None, "valid_through": None, "final_url": final}

    if status in (404, 410):
        return {"verdict": "dead", "reasons": ["HTTP %s" % status],
                "date_posted": None, "valid_through": None, "final_url": final}
    if status and int(status) >= 500:
        return {"verdict": "unknown", "reasons": ["HTTP %s, server error" % status],
                "date_posted": None, "valid_through": None, "final_url": final}

    if looks_like_board_index(final):
        return {"verdict": "dead",
                "reasons": ["redirected to the board index, which is what a pulled listing does"],
                "date_posted": None, "valid_through": None, "final_url": final}

    text = visible_text(html)
    for phrase in CLOSED_PHRASES:
        if phrase in text:
            return {"verdict": "dead", "reasons": ["page says: %r" % phrase],
                    "date_posted": None, "valid_through": None, "final_url": final}

    ld = job_posting_ld(html) or {}
    date_posted = _parse_date(ld.get("datePosted"))
    valid_through = _parse_date(ld.get("validThrough"))

    if valid_through and valid_through < now:
        return {"verdict": "dead",
                "reasons": ["validThrough %s has passed" % valid_through.date()],
                "date_posted": date_posted.isoformat() if date_posted else None,
                "valid_through": valid_through.isoformat(), "final_url": final}

    has_apply = any(m in text for m in APPLY_MARKERS)
    if has_apply:
        reasons.append("apply affordance present on the page")

    if date_posted:
        age = (now - date_posted).days
        reasons.append("posted %s, %d days old" % (date_posted.date(), age))
        if age > max_age_days:
            return {"verdict": "stale",
                    "reasons": reasons + ["older than the %d day window" % max_age_days],
                    "date_posted": date_posted.isoformat(),
                    "valid_through": valid_through.isoformat() if valid_through else None,
                    "final_url": final}
        return {"verdict": "live", "reasons": reasons,
                "date_posted": date_posted.isoformat(),
                "valid_through": valid_through.isoformat() if valid_through else None,
                "final_url": final}

    if has_apply:
        return {"verdict": "live",
                "reasons": reasons + ["no posted date published, apply path is open"],
                "date_posted": None,
                "valid_through": valid_through.isoformat() if valid_through else None,
                "final_url": final}

    return {"verdict": "unknown",
            "reasons": ["no closed marker, no posted date and no apply affordance found"],
            "date_posted": None, "valid_through": None, "final_url": final}


def main():
    payload = json.load(sys.stdin)
    out = check(
        payload["url"], payload.get("html", ""),
        final_url=payload.get("final_url"), status=payload.get("status", 200),
        max_age_days=payload.get("max_age_days", 30),
    )
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
