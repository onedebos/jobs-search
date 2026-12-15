#!/usr/bin/env python3
"""
Generic propensity scorer for the cueversa:fetch-jobs skill.

Answers one question deterministically: how likely is THIS user to actually
get THIS job? Outputs a Fit Score on a 0-10 scale that the Notion board sorts
on, so scoring a job and ranking the board are the same action.

Unlike a hardcoded personal scorer, every user-specific signal comes from the
profile section of cueversa.config.json:

  skills                      - lower-cased tokens the user's CV can defend
  known_gaps                  - required-skill keywords the user cannot defend
  comp_floor / currency       - minimum acceptable comp (numeric)
  level_sweet_spot            - a rung of level_ladder, e.g. "senior", "band 6",
                                "head of department", "associate"
  level_ladder                - optional ordered list of levels for the user's
                                field, lowest first (e.g. nursing: ["band 5",
                                "band 6", "band 7", "band 8a"]; law: ["paralegal",
                                "associate", "senior associate", "counsel",
                                "partner"]). Without it a generic ladder is used.
  term_aliases                - optional {"variant": "canonical"} spellings for
                                the field (e.g. {"rgn": "registered nurse"})
  direct_channels             - optional extra apply channels that count as
                                direct-to-employer (e.g. "nhs-jobs", "usajobs")
  identity_keywords           - e.g. ["java", "backend"]; roles whose title and
                                must-haves match get a small identity bonus
  contract_friendly           - bool; contract roles get a boost if true
  flight_risk_perm_employers  - flagship employers where perm-without-referral
                                is penalised for this user
  role_categories              - named sourcing lanes in the user's field, e.g.
                                acute nursing and community nursing, or growth
                                and brand marketing, one with extra priority. Each
                                entry: {key, title_keywords[], priority_bonus}.
                                A job is matched to a category by title keyword
                                overlap (Claude may also set job["role_category"]
                                explicitly when the title is ambiguous but the
                                work clearly fits a lane).
  evidence_bank                 - the user's real, provable accomplishments,
                                tagged by signal, e.g. {"tag": "acute-care",
                                "strength": 1.0, "text": "..."}. This is the
                                anchor for "why is this person obviously
                                credible for this role" - matched against each
                                job's signal_tags (set by Claude when reading
                                the JD, not guessed by this script).
  negative_signals               - phrases whose presence in the JD/title should
                                pull fit down (e.g. "quota-carrying", "product
                                manager", "account management").

Weights (fixed): skills/JD keyword match 35% (0-3.5), evidence-to-role fit 30%
(0-3.0), seniority+comp fit 20% (0-2.0), signal strength 15% (0-1.5). Evidence
carries more weight than literal keyword coverage on purpose - a role can score
well on a moderate ATS match if the user has compelling, tagged real-world
evidence that proves the job's actual requirements. Effort-to-apply is
deliberately not weighted.

Usage:
    python3 score.py --config cueversa.config.json < jobs.json > scored.json

Input: a JSON job dict or list of dicts. Keys (all optional, more = better):
    title, company, type ("Perm"|"Contract"|"FTE"|"Contractor"), level,
    comp_max (numeric max of the band in config currency), jd_must_haves [str],
    referral_available (bool), recruiter_warm (bool), days_since_posted (int),
    apply_channel (str), employer_key (str or null for masked agency listings),
    signal_tags [str] (evidence-bank tags this role's real work touches - set
    by Claude reading the JD, e.g. ["customer-facing", "apis-sdks", "payments"]),
    role_category (str, one of profile.role_categories[].key, or omitted to let
    title-keyword matching decide), negative_hits [str] (negative_signals
    phrases actually found in this JD - set by Claude, not guessed here)

Output: the same list with a "_score" dict added to each job:
    {"fit_score", "breakdown", "flags", "confidence_band", "role_category",
     "credibility_note"}
Run best_per_company() (via --active-employers) to add "_company_decision".
"""
from __future__ import annotations

import argparse
import json
import re
import sys

LEVELS_BELOW = {"junior", "graduate", "associate", "mid", "intermediate"}
LEVELS_STRETCH = {"staff", "lead", "tech lead"}
LEVELS_OVERSHOOT = {"principal", "architect", "distinguished", "head", "director"}
DIRECT_CHANNELS = {"greenhouse", "ashby", "lever", "workday", "company-ats", "direct"}
AGGREGATOR_CHANNELS = {"linkedin-easy-apply", "indeed", "aggregator"}


def _tokens(values):
    return {str(v).strip().lower() for v in values or [] if str(v).strip()}


# Words that carry no matching signal in either a JD requirement or a skill
# entry. Dropping them stops "experience with X" and "X" from looking different.
_STOP = {
    "and", "or", "the", "a", "an", "of", "for", "with", "in", "to", "on", "at",
    "experience", "strong", "proven", "ability", "able", "skills", "skill",
    "knowledge", "using", "use", "etc", "including", "such", "as", "across",
    "working", "work", "hands", "deep", "solid", "good", "excellent",
}

_WORD = re.compile(r"[^a-z0-9+#.]+")


def _singular(word: str) -> str:
    """Crude depluralisation so 'apis' and 'api' are the same token."""
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("es") and not word.endswith("ses"):
        return word[:-2]
    if len(word) > 2 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


# Spelling variants of the same thing. Deliberately tiny and deliberately not
# semantic: each entry is two ways of writing one word, never two related ideas.
# Prefix matching was considered and rejected, because it makes "Salesforce"
# match "sales".
_ALIASES = {
    "restful": "rest",
    "k8s": "kubernetes",
    "postgres": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "golang": "go",
    "ci/cd": "cicd",
}


_EXTRA_ALIASES: dict = {}


def set_aliases(extra: dict | None) -> None:
    """Merge field-specific spelling variants from profile.term_aliases."""
    _EXTRA_ALIASES.clear()
    for k, v in (extra or {}).items():
        _EXTRA_ALIASES[str(k).lower()] = str(v).lower()


def _norm_tokens(text) -> set:
    """Normalise a phrase to its meaningful, singularised tokens.

    'REST / JSON APIs' and 'REST API integrations' both reduce to sets sharing
    {rest, api}, which is the overlap the old matcher could not see.
    """
    flat = _WORD.sub(" ", str(text).lower())
    out = set()
    for w in flat.split():
        if not w or w in _STOP:
            continue
        # Keep dots inside a token (node.js, .net) but never on its edges, or
        # "integrations." and "integration" read as different words and a
        # sentence-final full stop silently fails a provenance check.
        w = w.strip(".")
        if not w or w in _STOP:
            continue
        w = _singular(w)
        out.add(_EXTRA_ALIASES.get(w, _ALIASES.get(w, w)))
    return out


# Overlap required, measured against the shorter phrase so a terse skill entry
# is not punished for being terse. 0.6 keeps "project management" from matching
# "community management" on the shared word alone.
_OVERLAP_MIN = 0.6


def _matches(skill: str, pool) -> bool:
    """True when a JD requirement and any profile skill mean the same thing.

    Token-set matching, not substring containment. The old implementation asked
    whether one whole string appeared inside the other, so a JD saying
    'REST API integrations' scored zero against a profile listing
    'REST / JSON APIs'. That produced skills_match of 0.0 on roles that were
    plainly strong, and it rewarded restating the profile's own wording, which
    is how a run can inflate its own Fit Score. Observed 2026-09-18.
    """
    want = _norm_tokens(skill)
    if not want:
        return False
    for entry in pool or []:
        have = _norm_tokens(entry)
        if not have:
            continue
        if want == have or want <= have or have <= want:
            return True
        shared = want & have
        if shared and len(shared) / min(len(want), len(have)) >= _OVERLAP_MIN:
            return True
    return False


def _skills_match(job: dict, profile: dict):
    """0-3.5 points. Coverage of the JD's must-haves by the user's skill set.

    Deliberately capped below evidence-match (see _evidence_match) - literal
    keyword coverage is a weaker predictor for this user's target roles than
    real, provable evidence, and should never single-handedly sink a role a
    human would recognise as an obvious fit.
    """
    must = [s.strip().lower() for s in job.get("jd_must_haves", []) if s.strip()]
    skills = _tokens(profile.get("skills"))
    gaps = _tokens(profile.get("known_gaps"))
    flags = []
    if not must:
        flags.append("no jd_must_haves parsed - skills score is a placeholder")
        return 2.5, flags

    # Provenance gate. A requirement only counts if it actually appears in the
    # posting. Without this, a caller can copy the candidate's own profile.skills
    # into jd_must_haves and score 3.5 out of 3.5 against themselves: the scorer
    # is handed its own answer key and measures nothing. Observed 2026-09-18,
    # where that turned a 6.1 into a 9.2 on the same role.
    jd_text = job.get("jd_text") or ""
    if jd_text:
        jd_tokens = _norm_tokens(jd_text)
        verified, unverified = [], []
        for phrase in must:
            if _norm_tokens(phrase) <= jd_tokens:
                verified.append(phrase)
            else:
                unverified.append(phrase)
        if unverified:
            flags.append(
                "UNVERIFIED jd_must_haves dropped, not found in the JD text: %s. "
                "Requirements must be quoted from the posting, never restated from "
                "profile.skills." % ", ".join(sorted(unverified)[:6])
            )
        must = verified
        if not must:
            flags.append(
                "EXTRACTION FAILED PROVENANCE: not one jd_must_have appears in the JD. "
                "Scored 0.0 rather than the neutral placeholder, because supplying "
                "requirements the posting does not contain is worse than supplying "
                "none. Redo the extraction from the posting and re-score."
            )
            return 0.0, flags
    else:
        flags.append(
            "jd_text not supplied - jd_must_haves are UNVERIFIED and this skills "
            "score is not auditable. Pass the JD verbatim to make it trustworthy."
        )

    covered = 0
    gaps_hit = []
    for skill in must:
        if _matches(skill, skills):
            covered += 1
        elif _matches(skill, gaps):
            gaps_hit.append(skill)

    coverage = covered / len(must)
    base = coverage * 3.5

    # Identity bonus: when the role title AND the must-haves speak the user's
    # primary identity (e.g. "solutions engineer", "customer engineering"),
    # a clean current-identity match materially improves screen pass-through.
    idents = _tokens(profile.get("identity_keywords"))
    title = job.get("title", "").lower()
    if idents and any(i in title for i in idents) and any(
        _matches(i, set(must)) or any(i in m for m in must) for i in idents
    ):
        base = min(3.5, base + 0.25)

    if gaps_hit:
        base = max(0.0, base - min(1.5, 0.45 * len(gaps_hit)))
        flags.append(
            f"hard must-have gap(s): {', '.join(gaps_hit)} (reframe or deprioritise)"
        )
    if coverage < 0.6:
        flags.append(
            f"skills coverage {coverage:.0%} < 60% target - weak ATS match "
            "(check _evidence_match before treating this as a real gap)"
        )
    return round(base, 2), flags


def _resolve_role_category(job: dict, profile: dict):
    """Match a job to one of profile.role_categories by explicit tag or title
    keywords. Categories may overlap (FDE and Lane A/B are allowed to both
    match) - return the single best match for scoring/board purposes, but
    note when more than one applied.
    """
    cats = profile.get("role_categories") or []
    if not cats:
        return None, []
    explicit = (job.get("role_category") or "").strip().lower()
    title = (job.get("title") or "").lower()
    matches = []
    for cat in cats:
        key = (cat.get("key") or "").strip().lower()
        if not key:
            continue
        kws = _tokens(cat.get("title_keywords"))
        if explicit == key or (kws and any(kw in title for kw in kws)):
            matches.append(cat)
    if not matches:
        return None, []
    if explicit:
        chosen = next((c for c in matches if (c.get("key") or "").lower() == explicit), matches[0])
    else:
        # Prefer the category with the highest priority_bonus when several
        # title-keyword sets match the same listing (e.g. FDE + Lane B).
        chosen = max(matches, key=lambda c: c.get("priority_bonus", 0) or 0)
    others = [c.get("key") for c in matches if c is not chosen]
    return chosen, others


def _evidence_match(job: dict, profile: dict, category: dict | None):
    """0-3.0 points. This is the "why is this person obviously credible for
    this role, based on real past evidence" check, made deterministic: overlap
    between the job's signal_tags (set by Claude reading the JD - never
    guessed here) and the user's tagged evidence_bank, weighted by each
    evidence item's declared strength (0-1). Adds the matched category's
    priority_bonus on top (e.g. Lane B / fintech customer engineering gets
    extra priority per the user's standing instruction).

    If the JD carries no signal_tags at all, this returns a neutral 1.5 with
    a flag - Claude has not done the credibility read yet, and this score is
    not final until it has.
    """
    flags = []
    tags = _tokens(job.get("signal_tags"))
    bank = profile.get("evidence_bank") or []
    if not tags:
        flags.append(
            "no signal_tags set on this job - evidence match not yet assessed; "
            "read the JD and answer 'why is this person obviously credible for "
            "this role' before treating this fit score as final"
        )
        return 1.5, flags

    if not bank:
        flags.append("profile.evidence_bank is empty - evidence match cannot be scored")
        return 0.0, flags

    matched = []
    total_strength = 0.0
    for item in bank:
        item_tag = str(item.get("tag", "")).strip().lower()
        if not item_tag:
            continue
        if item_tag in tags:
            strength = float(item.get("strength", 1.0) or 0.0)
            total_strength += strength
            matched.append(item_tag)

    # Diminishing returns past ~3 strong matches - the point is credibility,
    # not stacking every tag that happens to overlap.
    base = min(2.5, total_strength * 0.9)

    cat_bonus = 0.0
    if category:
        cat_bonus = float(category.get("priority_bonus", 0) or 0.0)
        if cat_bonus:
            flags.append(f"role_category '{category.get('key')}' priority bonus applied")

    pts = round(min(3.0, base + cat_bonus), 2)

    if matched:
        flags.append(f"evidence match on: {', '.join(sorted(set(matched)))}")
    else:
        flags.append(
            "no evidence_bank tag matched this job's signal_tags - the "
            "'obviously credible' test fails; this role should not score high "
            "on fit alone even if the ATS/keyword match looks good"
        )

    return pts, flags


def _negative_signals(job: dict, profile: dict):
    """Return a fit-score penalty (0 to -3.0) and flags for negative_hits -
    phrases Claude found in the JD/title that match profile.negative_signals
    (pure account management, quota-carrying sales, PM/PO roles, project-
    management-heavy roles, a specific ecosystem the user has never used,
    highly specialised ML/research without transferable evidence, demo-heavy
    roles with little implementation work). Each hit costs 1.0, capped at -3.0
    so one bad phrase doesn't zero out an otherwise strong match by itself,
    but two or three genuinely do.
    """
    hits = [h.strip().lower() for h in job.get("negative_hits", []) if str(h).strip()]
    if not hits:
        return 0.0, []
    penalty = -min(3.0, 1.0 * len(hits))
    flags = [f"negative signal(s): {', '.join(sorted(set(hits)))} (fit reduced)"]
    return round(penalty, 2), flags


def _ladder_rank(level: str, ladder: list):
    """Index of the ladder rung this level names, longest rung text first."""
    hits = [(len(r), i) for i, r in enumerate(ladder) if r and (level == r or level.startswith(r) or r in level)]
    return max(hits)[1] if hits else None


def _seniority_comp(job: dict, profile: dict):
    """0-2.0 points. Level alignment against the sweet spot + comp floor."""
    flags = []
    pts = 2.0
    sweet = (profile.get("level_sweet_spot") or "senior").lower()
    level = (job.get("level") or "").lower().strip()
    ladder = [str(x).lower().strip() for x in profile.get("level_ladder") or []]

    rank_job = _ladder_rank(level, ladder) if (ladder and level) else None
    rank_sweet = _ladder_rank(sweet, ladder) if ladder else None
    if rank_job is not None and rank_sweet is not None:
        gap = rank_job - rank_sweet
        if gap == 1:
            pts -= 0.4
            flags.append(f"level '{level}' is a mild stretch above the '{sweet}' sweet spot")
        elif gap >= 2:
            pts -= 0.8
            flags.append(f"level '{level}' over-shoots the '{sweet}' identity - match CV language carefully")
        elif gap == -1:
            pts -= 0.6
            flags.append(f"level '{level}' is one step below '{sweet}' - check it is still worth it")
        elif gap <= -2:
            pts -= 1.2
            flags.append(f"level '{level}' under-shoots - risk of over-qualified screen-out")
    elif not level or level.startswith(sweet) or level in {"sse", "senior i", "senior ii"} and sweet == "senior":
        pass
    elif level in LEVELS_STRETCH:
        if sweet in ("staff", "lead", "principal"):
            pass
        else:
            pts -= 0.4
            flags.append(f"level '{level}' is a mild stretch above the '{sweet}' sweet spot")
    elif level in LEVELS_OVERSHOOT:
        if sweet == "principal":
            pass
        else:
            pts -= 0.8
            flags.append(f"level '{level}' over-shoots the '{sweet}' identity - match CV language carefully")
    elif level in LEVELS_BELOW:
        if sweet in LEVELS_BELOW:
            pass
        else:
            pts -= 1.2
            flags.append(f"level '{level}' under-shoots - risk of over-qualified screen-out")

    floor = profile.get("comp_floor")
    cur = profile.get("currency", "")
    comp = job.get("comp_max", job.get("comp_gbp_max"))
    if comp is not None and floor:
        if comp < floor:
            pts -= 0.6
            flags.append(f"comp ~{cur}{comp:,} below {cur}{floor:,} floor")
    else:
        flags.append("comp unknown - not penalised, verify before applying")

    return round(max(0.0, pts), 2), flags


def _signal(job: dict, profile: dict):
    """0-1.5 points. Referral, warmth, freshness, channel, contract fit."""
    flags = []
    pts = 0.6

    if job.get("referral_available"):
        pts += 0.48
        flags.append("referral available - highest-leverage, bypasses comparative screen")
    if job.get("recruiter_warm"):
        pts += 0.24

    age = job.get("days_since_posted")
    if age is not None:
        if age <= 3:
            pts += 0.3
        elif age <= 7:
            pts += 0.18
        elif age > 21:
            pts -= 0.18
            flags.append(f"posting is {age}d old - likely deep applicant pool")

    channel = (job.get("apply_channel") or "").lower()
    if channel in DIRECT_CHANNELS | _tokens(profile.get("direct_channels")):
        pts += 0.18
    elif channel in AGGREGATOR_CHANNELS:
        pts -= 0.06

    employer = (job.get("company") or "").lower()
    jtype = job.get("type", "Perm")
    flagships = _tokens(profile.get("flight_risk_perm_employers"))
    if (
        jtype == "Perm"
        and any(e in employer for e in flagships)
        and not job.get("referral_available")
    ):
        pts -= 0.36
        flags.append("perm flagship + no referral - comparative screen risk, get a referral first")

    if jtype in ("Contract", "Contractor") and profile.get("contract_friendly"):
        pts += 0.24
        flags.append("contract role - independent history is a strength here, prioritise")

    return round(max(0.0, min(1.5, pts)), 2), flags


def score_job(job: dict, profile: dict) -> dict:
    set_aliases(profile.get("term_aliases"))
    category, other_categories = _resolve_role_category(job, profile)
    s_skills, f1 = _skills_match(job, profile)
    s_evidence, f_ev = _evidence_match(job, profile, category)
    s_senior, f2 = _seniority_comp(job, profile)
    s_signal, f3 = _signal(job, profile)
    s_negative, f_neg = _negative_signals(job, profile)
    fit = max(0.0, min(10.0, round(s_skills + s_evidence + s_senior + s_signal + s_negative, 1)))

    all_flags = f1 + f_ev + f2 + f3 + f_neg

    if fit >= 8.0 and not any("gap" in f or "negative signal" in f for f in all_flags):
        band = "high"
    elif fit >= 6.5:
        band = "medium"
    else:
        band = "low"
    if band == "high" and any("stretch" in f or "over-shoot" in f for f in f2):
        band = "medium"
    if s_negative < 0:
        band = "low" if fit < 7.0 else band

    # A low keyword score next to a strong evidence score is the scorer's known
    # blind spot, not a real gap: JDs describe the same work in their own words.
    # Say so out loud, so a human sees the artifact rather than the number
    # quietly deciding. Never resolve it by restating the profile's own phrasing
    # in jd_must_haves, which inflates the score instead of measuring anything.
    provenance_failed = any("FAILED PROVENANCE" in f for f in f1)
    skills_artifact = s_skills < 1.4 and s_evidence >= 2.0 and not provenance_failed
    if skills_artifact:
        all_flags.append(
            "SUSPECTED SCORER ARTIFACT: keyword coverage is low while the evidence "
            "match is strong. The JD likely describes this work in different words. "
            "Card it flagged 'Needs manual review' and say so; do not rewrite "
            "jd_must_haves to chase a higher number."
        )
        if band == "low":
            band = "medium"

    credible = any("evidence match on" in f for f in f_ev)
    if credible:
        credibility_note = "Evidence-bank match found - this fit score is grounded in real proof, not just keywords."
    elif any("not yet assessed" in f for f in f_ev):
        credibility_note = "UNASSESSED: read the JD and set signal_tags before trusting this score."
    else:
        credibility_note = (
            "No evidence-bank match - could not answer 'why is this person obviously "
            "credible for this role' from real past evidence. Treat this score as soft "
            "even if the raw number looks decent."
        )

    return {
        "fit_score": fit,
        "breakdown": {
            "skills_match_0_3p5": s_skills,
            "evidence_match_0_3": s_evidence,
            "seniority_comp_0_2": s_senior,
            "signal_0_1p5": s_signal,
            "negative_signals_penalty": s_negative,
        },
        "flags": all_flags,
        "confidence_band": band,
        "skills_match_may_be_artifact": skills_artifact,
        "role_category": category.get("key") if category else None,
        "role_category_also_matched": other_categories,
        "credibility_note": credibility_note,
    }


def best_per_company(scored: list, existing_active_employer_keys=None) -> list:
    """
    Enforce one best-fit application per hiring employer.

    Each item needs "_score" and an "employer_key": the normalised DIRECT
    employer name, or None for agency listings whose real employer is hidden
    (those are never collapsed together). Items whose employer already has an
    active card, or lost to a higher-scoring role this run, are annotated
    "_company_decision": "backlog"; winners get "identified".
    """
    existing = set(existing_active_employer_keys or set())
    ranked = sorted(scored, key=lambda j: j.get("_score", {}).get("fit_score", 0), reverse=True)
    chosen = set()
    for item in ranked:
        key = item.get("employer_key")
        fit = item.get("_score", {}).get("fit_score", 0)
        if not key:
            item["_company_decision"] = "identified"
            item["_company_reason"] = "employer unknown (agency listing) - not collapsed"
        elif key in existing:
            item["_company_decision"] = "backlog"
            item["_company_reason"] = f"company already active on board ({key}) - park"
        elif key in chosen:
            item["_company_decision"] = "backlog"
            item["_company_reason"] = f"lower-fit duplicate at {key} this run"
        else:
            chosen.add(key)
            item["_company_decision"] = "identified"
            item["_company_reason"] = f"best fit at {key} (Fit {fit})"
    return ranked


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True, help="path to cueversa.config.json")
    ap.add_argument(
        "--active-employers",
        default="",
        help="comma-separated employer_keys that already have an active card",
    )
    args = ap.parse_args()

    with open(args.config) as fh:
        cfg = json.load(fh)
    profile = cfg.get("profile", cfg)

    data = json.load(sys.stdin)
    jobs = data if isinstance(data, list) else [data]
    for job in jobs:
        job["_score"] = score_job(job, profile)

    active = {k.strip().lower() for k in args.active_employers.split(",") if k.strip()}
    out = best_per_company(jobs, active)
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
