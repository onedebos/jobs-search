#!/usr/bin/env python3
"""Deterministic dedupe keys for the Cueversa board.

Two cards describe the same role when their normalised keys match. Doing this in
prose produced a live miss on this board: an Applied card titled
"AI Forward Deployed Engineer, London" did not match an Identified card titled
"AI Forward Deployed Engineer - London", because the only difference was a comma
against a hyphen, and the Applied card carried no JD URL to fall back on. The
duplicate survived every dedupe pass and was packed a second time.

Usage
-----
As a module:

    from dedupe_key import card_key, url_key, similarity, classify

    classify(new_role, existing_cards)  -> ("duplicate" | "suspect" | "new", card_or_None, why)

As a CLI (reads one JSON object on stdin, writes the verdict as JSON):

    {"candidate": {...}, "cards": [{...}, ...]}

Each role/card is a dict with at least "company" and "role"; "jd_url", "status"
and "id" are used when present.
"""

import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import urlsplit

# Legal-entity suffixes carry no identity: "Stripe" and "Stripe, Inc." are one
# employer. Order matters only in that longer forms are stripped first.
_COMPANY_SUFFIXES = [
    "incorporated", "corporation", "limited", "holdings", "group",
    "technologies", "technology", "labs", "inc", "llc", "ltd", "plc", "corp",
    "co", "gmbh", "bv", "nv", "sa", "sas", "srl", "ab", "as", "oy", "pty",
    "pte", "kk", "ag", "spa", "aps",
]

# Trailing noise on a role title: location and arrangement qualifiers that vary
# between the same role's two postings. Levels (senior, staff, lead, principal)
# are deliberately NOT stripped, because they distinguish genuinely different
# roles at the same employer.
_ROLE_NOISE = [
    "remote", "hybrid", "onsite", "on site", "full time", "fulltime",
    "part time", "parttime", "contract", "permanent", "perm", "fte",
    "emea", "uk", "united kingdom", "gb", "england", "london", "us", "usa",
    "united states", "eu", "europe", "apac", "amer", "north america",
    "f m", "m f", "m w d", "d f m", "all genders", "any gender",
]

_REQ_ID = re.compile(r"\b(?:job|req|requisition|ref|reference|id|no|number)\s*[:#-]?\s*[a-z0-9-]{3,}\b")
_PUNCT = re.compile(r"[^a-z0-9]+")


def _fold(text):
    """Lowercase, strip accents, turn every run of punctuation into one space."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    # A comma, a hyphen, an en dash, a slash and a bullet are all just a break.
    text = _PUNCT.sub(" ", text)
    return " ".join(text.split())


def norm_company(company):
    """Normalise an employer name to its identity tokens."""
    folded = _fold(company)
    tokens = folded.split()
    while tokens and tokens[-1] in _COMPANY_SUFFIXES:
        tokens.pop()
    return " ".join(tokens)


def norm_role(role):
    """Normalise a role title: fold punctuation, drop req ids and trailing noise."""
    folded = _fold(role)
    folded = _REQ_ID.sub(" ", folded)
    folded = " ".join(folded.split())
    # Strip noise phrases wherever they appear as whole tokens at the tail.
    changed = True
    while changed:
        changed = False
        for noise in sorted(_ROLE_NOISE, key=len, reverse=True):
            if folded == noise:
                continue
            if folded.endswith(" " + noise):
                folded = folded[: -(len(noise) + 1)].strip()
                changed = True
    return " ".join(folded.split())


def card_key(company, role):
    """The canonical `company|role` dedupe key."""
    return norm_company(company) + "|" + norm_role(role)


def company_match(a, b):
    """True when two normalised employer names denote the same employer.

    Exact equality, or one name's tokens being a subset of the other's, so that
    "Cognition" and "Cognition AI", or "Meta" and "Meta Platforms", are one
    employer. A subset match alone never decides a duplicate: the role test below
    still has to agree, which is what keeps "Apollo" and "Apollo Global
    Management" from silently collapsing.
    """
    if not a or not b:
        return False
    if a == b:
        return True
    ta, tb = set(a.split()), set(b.split())
    return ta <= tb or tb <= ta


def url_key(jd_url):
    """Host plus path, lowercased, without a trailing slash or query string."""
    if not jd_url:
        return None
    parts = urlsplit(str(jd_url).strip())
    host = (parts.netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = (parts.path or "").rstrip("/").lower()
    if not host and not path:
        return None
    return host + path


def similarity(a, b):
    """Token-set similarity in [0.0, 1.0] over two already-normalised strings."""
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return 0.0
    jaccard = len(ta & tb) / len(ta | tb)
    ordered = SequenceMatcher(None, a, b).ratio()
    # Average the two so neither word order nor word choice alone decides it.
    return round((jaccard + ordered) / 2, 4)


DUPLICATE_AT = 0.90
SUSPECT_AT = 0.72

TERMINAL_STATUSES = {
    "applied", "recruiter call", "interview", "offer", "closed", "rejected",
}


def classify(candidate, cards):
    """Decide whether `candidate` is already on the board.

    Returns (verdict, matched_card, why) where verdict is one of:

      "duplicate" - same role, do not create a card, do not pack
      "suspect"   - probably the same role; a human decision is required
      "new"       - no match

    A URL match is decisive. Without one, an exact normalised key match is
    decisive. Without either, a high title similarity at the same employer is a
    duplicate, and a middling one is a suspect rather than a silent pass.
    """
    c_url = url_key(candidate.get("jd_url"))
    c_company = norm_company(candidate.get("company"))
    c_role = norm_role(candidate.get("role"))

    best = None
    for card in cards:
        k_url = url_key(card.get("jd_url"))
        k_company = norm_company(card.get("company"))
        k_role = norm_role(card.get("role"))

        if c_url and k_url and c_url == k_url:
            return "duplicate", card, "JD URL matches on host and path"

        if not company_match(c_company, k_company):
            continue

        if c_role == k_role:
            return "duplicate", card, "normalised company and role match"

        score = similarity(c_role, k_role)
        if best is None or score > best[0]:
            best = (score, card)

    if best:
        score, card = best
        if score >= DUPLICATE_AT:
            return "duplicate", card, (
                "same employer, title similarity %.2f, no JD URL to separate them" % score
            )
        if score >= SUSPECT_AT:
            return "suspect", card, (
                "same employer, title similarity %.2f, needs a human decision" % score
            )

    return "new", None, "no match on URL, key or title"


def is_hard_stop(card):
    """True when a matched card's status forbids packing or submitting again."""
    return str(card.get("status", "")).strip().lower() in TERMINAL_STATUSES


def main():
    payload = json.load(sys.stdin)
    verdict, card, why = classify(payload["candidate"], payload.get("cards", []))
    out = {
        "verdict": verdict,
        "why": why,
        "key": card_key(payload["candidate"].get("company"), payload["candidate"].get("role")),
        "matched_card_id": (card or {}).get("id"),
        "matched_status": (card or {}).get("status"),
        "hard_stop": bool(card) and is_hard_stop(card),
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
