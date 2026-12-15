#!/usr/bin/env python3
"""
ats_triage.py - offline triage for Cueversa ATS-feed sourcing.

Runs with NO network. Cloud sandboxes usually block scripted HTTP to ATS hosts,
so the agent retrieves each feed with WebFetch under a strict extraction
contract (see ../references/ats-registry.md) and pipes the rows in here. This
script does the deterministic part:

 1. decide SOURCE_COVERAGE_COMPLETE vs SOURCE_COVERAGE_INCOMPLETE
 2. filter: lane match (from config role_categories), location (from config
    profile.location_rules), freshness on the TRUE publication date only
 3. emit the shortlist worth a Supabase lookup and then a JD read

Dedupe is NOT decided here. Supabase (cueversa_api.resolve_existing_role) is the
only dedupe authority. --board is optional: if given (a Notion snapshot, used
only when Supabase is not connected), obvious board matches are dropped early.

Freshness rule (do not relax):
 - gate ONLY on the provider's true publication field
 - updated_at is NEVER a substitute for posted_at
 - no true publication date -> UNVERIFIED (neither fresh nor stale)

Input (stdin): {"provider","token","employer","declared_total","rows":[...]}
  row: {"job_id","title","location","posted_at"|null,"updated_at"|null,"url"}
Usage: python3 ats_triage.py --config cueversa.config.json [--board board.json] [--today YYYY-MM-DD] < feed.json
"""
import argparse
import datetime
import json
import re
import sys

TRUE_PUBLICATION_FIELD = {"greenhouse": "first_published", "lever": "createdAt",
                          "ashby": "publishedAt", "workable": "published_on"}
NO_FRESHNESS = {"smartrecruiters", "teamtailor", "pinpoint", "greenhouse_eu", "personio", "recruitee"}
UNPAGEABLE = {"ashby", "workable"}

# No built-in title rejects: one person's reject ("marketing", "designer",
# "recruiter") is another's target role. Rejects come only from
# profile.hard_title_reject, which setup fills from the user's own answers.


def parse_dt(v):
    if v in (None, "", "null"):
        return None
    s = str(v).strip()
    if re.fullmatch(r"\d{12,13}", s):
        return datetime.datetime.fromtimestamp(int(s) / 1000, datetime.timezone.utc)
    s = s.replace("Z", "+00:00")
    try:
        d = datetime.datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        try:
            return datetime.datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            return None


def _alt(terms):
    terms = [t for t in (terms or []) if t]
    if not terms:
        return None
    return re.compile(r"\b(" + "|".join(re.escape(t.lower()) for t in terms) + r")\b", re.I)


class Rules:
    def __init__(self, cfg):
        prof = cfg.get("profile", {})
        loc = prof.get("location_rules", {})
        self.ok = _alt(loc.get("accept_terms", []))
        self.reject_unless_remote = _alt(loc.get("reject_unless_remote_terms", []))
        self.reject = _alt(loc.get("reject_terms", []))
        self.lanes = {}
        for rc in prof.get("role_categories", []):
            key = rc.get("key")
            kws = [k.lower() for k in rc.get("title_keywords", []) if not str(k).startswith("example:")]
            if key and kws and not str(key).startswith("example:"):
                self.lanes[key] = kws
        extra = prof.get("hard_title_reject", [])
        self.title_reject = _alt(list(extra))
        self.max_age = int(cfg.get("run", {}).get("max_posting_age_days", prof.get("posted_within_days", 7)))

    def location(self, loc):
        if not loc:
            return "UNKNOWN", "no location string"
        if self.reject_unless_remote and self.reject_unless_remote.search(loc) and not re.search(r"remote", loc, re.I):
            return "REJECT", "not reachable for on-site work: " + loc
        if self.ok and self.ok.search(loc):
            return "PASS", loc
        if self.reject and self.reject.search(loc):
            return "REJECT", "outside accepted locations: " + loc
        return "UNKNOWN", loc

    def lane(self, title):
        t = (title or "").lower()
        if self.title_reject and self.title_reject.search(t):
            return None
        for lane, kws in self.lanes.items():
            if any(k in t for k in kws):
                return lane
        return None


def freshness(provider, row, today, max_age):
    if provider in NO_FRESHNESS:
        return "UNVERIFIED", None, "none (provider exposes no publication date)"
    posted = parse_dt(row.get("posted_at"))
    if posted is None:
        why = "true publication field absent"
        if parse_dt(row.get("updated_at")) is not None:
            why += "; updated_at present but NOT substituted"
        return "UNVERIFIED", None, why
    age = (today - posted).days
    return ("FRESH" if age <= max_age else "STALE"), age, TRUE_PUBLICATION_FIELD.get(provider, "posted_at")


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def load_board(path):
    by_id, by_pair, by_url = set(), {}, set()
    if not path:
        return by_id, by_pair, by_url
    for r in json.load(open(path)):
        u = r.get("jd") or ""
        if u:
            by_url.add(u.rstrip("/").lower())
            m = re.search(r"/(?:jobs/)?([0-9a-f\-]{8,}|\d{5,})/?$", u)
            if m:
                by_id.add(m.group(1).lower())
        by_pair.setdefault((norm(r.get("company")), norm(r.get("role"))), r.get("status") or "")
    return by_id, by_pair, by_url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--board", default=None, help="optional Notion snapshot, only when Supabase is not connected")
    ap.add_argument("--today", default=None)
    a = ap.parse_args()
    rules = Rules(json.load(open(a.config)))
    payload = json.load(sys.stdin)
    today = parse_dt(a.today or payload.get("today") or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"))
    prov = str(payload["provider"]).lower()
    rows = payload.get("rows", [])
    declared = payload.get("declared_total")
    by_id, by_pair, by_url = load_board(a.board)

    emitted = len(rows)
    if declared is None:
        coverage, why = "SOURCE_COVERAGE_INCOMPLETE", "extraction did not declare a total; completeness unprovable"
    elif emitted < declared:
        coverage, why = "SOURCE_COVERAGE_INCOMPLETE", f"declared {declared}, extracted {emitted}"
    elif prov in UNPAGEABLE and emitted >= 40:
        coverage, why = "SOURCE_COVERAGE_INCOMPLETE", f"{prov} cannot paginate and board is large ({emitted}); truncation cannot be excluded"
    else:
        coverage, why = "SOURCE_COVERAGE_COMPLETE", f"declared {declared}, extracted {emitted}"

    kept, unverified, dupes, unknown_loc = [], [], [], []
    dropped = {"out_of_lane": 0, "location": 0, "stale": 0, "board_match": 0}
    for r in rows:
        title, loc = r.get("title"), r.get("location")
        lane = rules.lane(title)
        if not lane:
            dropped["out_of_lane"] += 1
            continue
        lv, _ = rules.location(loc)
        if lv == "REJECT":
            dropped["location"] += 1
            continue
        jid = str(r.get("job_id") or "").lower()
        url = (r.get("url") or "").rstrip("/").lower()
        pair = (norm(payload.get("employer")), norm(title))
        hit = ("job_id" if jid and jid in by_id else "url" if url and url in by_url
               else f"company|role (status={by_pair[pair]})" if pair in by_pair else None)
        if hit:
            dropped["board_match"] += 1
            dupes.append({"title": title, "matched_on": hit})
            continue
        fv, age, field = freshness(prov, r, today, rules.max_age)
        if fv == "STALE":
            dropped["stale"] += 1
            continue
        rec = {"job_id": r.get("job_id"), "title": title, "location": loc, "lane": lane,
               "location_verdict": lv, "freshness": fv, "age_days": age, "date_field_used": field, "url": r.get("url")}
        (kept if fv == "FRESH" else unverified).append(rec)
        if lv == "UNKNOWN":
            unknown_loc.append(title)

    print(json.dumps({
        "employer": payload.get("employer"), "provider": prov, "token": payload.get("token"),
        "coverage": coverage, "coverage_reason": why,
        "declared_total": declared, "rows_extracted": emitted,
        "shortlist_fresh_in_lane": kept,
        "freshness_unverified_in_lane": unverified,
        "location_unknown_titles": unknown_loc,
        "board_matches_removed": dupes,
        "dropped_counts": dropped,
        "next_step": "resolve_existing_role in Supabase for every shortlisted row before any JD read",
        "jd_reads_authorised": len(kept) + len(unverified)}, indent=1))


if __name__ == "__main__":
    main()
