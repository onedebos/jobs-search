#!/usr/bin/env python3
"""
cv_quality.py - Cueversa CV quality gate. Replaces keyword-count scoring.

Four separate checks, never blended into one number:

 1. REQUIREMENT COVERAGE (the gate). The agent reads the JD, extracts the
    requirements and maps each to evidence in the CV. This script does not guess
    meaning: it VERIFIES the map (every cited snippet must really appear in the
    CV) and does the weighted arithmetic.
        essential = 3, important = 2, desirable = 1   (logistics = not scored)
        covered = 1.0, partial = 0.5, gap = 0
    supported coverage = covered weight / weight the evidence bank can support (GATE >= 85%)
    overall coverage   = covered weight / weight of ALL requirements
    A requirement may be marked unsupported only with a reason naming the
    evidence-bank fact. If unsupported weight exceeds 40% of total: LOW FIT.

 2. FORMATTING AND LANGUAGE (gate). ATS-safe structure, spelling locale, banned
    phrases, barred claims, decorative separators, first person, skills the
    candidate does not hold, summary length, bullet budget, lead-evidence test.

 3. KEYWORD COVERAGE (informational, never a gate). Missing terms are split into
    "supported by the bank" and "no evidence, leave out". Terms repeated more than
    4 times are flagged as stuffing.

 4. REWRITE AUDIT. Every CV bullet must be listed in sources.json with the [id]s
    of the bank bullets it was written from. A number in a rewritten bullet that
    is not in its sources is a BLOCKER (fabrication guard).

Everything candidate- and field-specific lives in --rules (cv_rules.json,
written by cueversa:setup from the user's answers and field pack): barred
claims, skills not held, unverified skills, lane-only bullet ids, spelling
locale, extra banned phrases, field keyword bank, named terms, required
section headings and word limits (academic CVs set max_words high).

Exit code: 0 pass, 2 fail.

Usage:
  python3 cv_quality.py --cv cv.md --jd jd.txt --requirements requirements.json \\
      --sources sources.json --bank cv-copy.md --rules cv_rules.json \\
      [--lanes cv-lanes.md --lane FDE] [--report ATS_Report.txt] [--json]

requirements.json:
  [{"id": "R1", "text": "...", "tier": "essential|important|desirable|logistics",
    "status": "covered|partial|gap",
    "evidence": "verbatim snippet from the CV (required for covered/partial)",
    "supportable": true,              # false only for a genuine gap; then "reason" is required
    "reason": "answer_bank.skill_screeners.java = No", "note": "optional"}]

sources.json:
  {"bullets": [{"text": "<bullet text as in the CV>", "src": ["exp-2-b26"]}]}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher

WEIGHTS = {"essential": 3.0, "important": 2.0, "desirable": 1.0}
STATUS_SCORE = {"covered": 1.0, "partial": 0.5, "gap": 0.0}
GATE = 0.85
LOW_FIT_UNSUPPORTED_SHARE = 0.40

BANNED_PHRASES = [
    "mission-critical", "mission critical", "at scale", "enterprise-grade", "enterprise grade",
    "highly available", "robust", "seamless", "seamlessly", "spearhead", "first-class",
    "leverage", "leveraged", "leveraging", "passionate", "dynamic", "results-driven",
    "visionary", "synergy", "synergies", "cutting-edge", "cutting edge", "seasoned professional",
    "bridging the gap", "driving innovation", "drive innovation", "impactful solutions",
    "delivering impactful", "proven track record", "go-getter", "thought leader",
    "world-class", "best-in-class", "game-changing", "innovative", "rockstar", "ninja",
    "holistic", "detail-oriented",
]
DECORATIVE = ["|", "·", "•", "→", "►", "★", "✓", "◆", "▪", "–>", "->", "=>"]
EM_DASH = "—"

US_SPELLING = re.compile(
    r"\b(\w*(?:optimiz|organiz|recogniz|prioritiz|standardiz|customiz|utiliz|summariz|minimiz|"
    r"maximiz|authoriz|specializ|normaliz|operationaliz|productiz|monetiz|digitiz|"
    r"synchroniz|categoriz|visualiz|finaliz|centraliz|capitaliz|sanitiz|containeriz)\w*"
    r"|center(?:s|ed|ing)?|color\w*|behavior\w*|analyz\w*|modeling|labor|favor\w*|defense|"
    r"catalog(?:s|ed)?|fulfill(?:ment)?)\b",
    re.I,
)
US_WORDS = {"center", "centers", "centered", "color", "colors", "behavior", "behaviors",
            "labor", "modeling", "defense", "catalog", "catalogs", "fulfillment"}

FIRST_PERSON = re.compile(r"\b(I|I'm|I've|I'd|I'll|my|me|mine|myself)\b|\bI’(?:m|ve|d|ll)\b")
WEAK_OPENERS = ["responsible for", "duties included", "tasked with", "involved in", "assisted with",
                "helped with", "worked on", "in charge of"]
# Words that make a bullet concrete in any field. Field-specific named terms
# (tools, systems, customers, registrations) come from cv_rules.named_term_hints.
NAMED_HINT_BASE = ["API", "APIs", "CRM", "ERP", "KPI", "KPIs", "P&L", "SLA"]
NUM_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
             "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11",
             "twelve": "12", "fifteen": "15", "twenty": "20"}

# Field-neutral terms for the informational keyword report. Each user's
# field-specific terms come from cv_rules.keyword_bank (seeded from their field pack).
TERM_BANK = [
    "stakeholders", "stakeholder management", "leadership", "team leadership", "mentoring",
    "budget", "budgets", "reporting", "analysis", "project management", "programme management",
    "process improvement", "training", "compliance", "customer service", "negotiation",
    "presentation", "communication", "strategy", "planning", "documentation", "quality",
    "health and safety", "safeguarding", "data", "excel", "crm", "erp",
]
ESSENTIAL_HEADINGS = re.compile(
    r"(essential|must[- ]have|required|requirements|responsibilit|your role|the role|key skills|"
    r"core skills|what you.?ll do|what you bring|you will|qualifications)", re.I)
DESIRABLE_HEADINGS = re.compile(r"(desirable|nice[- ]to[- ]have|bonus|advantageous|preferred|plus)", re.I)
STANDARD_HEADINGS = ["experience", "skills", "education"]
# Words that mark a section as experience / skills / education, so field
# headings such as "Clinical experience", "Teaching experience",
# "Appointments" or "Qualifications and certifications" are understood.
SECTION_WORDS = {
    "experience": ["experience", "employment", "work history", "career history", "appointments", "positions"],
    "skills": ["skills", "competencies", "expertise", "tools"],
    "education": ["education", "qualifications", "training", "degrees"],
}


def section_kind(heading: str, extra: dict | None = None) -> str | None:
    h = heading.lower()
    words = {k: list(v) for k, v in SECTION_WORDS.items()}
    for k, v in (extra or {}).items():
        words.setdefault(k, []).extend(x.lower() for x in v)
    for kind in ("experience", "skills", "education"):
        if any(w in h for w in words[kind]):
            return kind
    return None

DEFAULT_RULES = {
    "spelling_locale": "en-GB",
    "extra_banned_phrases": [],
    "barred_claims": [],            # [{"pattern": "regex", "label": "..."}]
    "not_held": [],                 # skills the answer bank records as No
    "unverified": [],               # named in drafts but absent from the bank
    "lane_only_ids": {},            # {"FDE": ["exp-2-b26", ...]}
    "lane_only_patterns": {},       # {"FDE": [{"pattern": "\\b70\\+", "label": "70+ customers"}]}
    "tech_hint_terms": [],          # legacy name for named_term_hints
    "named_term_hints": [],         # tools, systems, customers, registrations from the bank
    "keyword_bank": [],             # field terms for the keyword report (from the field pack)
    "required_headings": ["experience", "skills", "education"],
    "section_aliases": {},          # {"experience": ["clinical placements"]}
    "summary_words": [50, 65],
    "max_words": 1100,
}


def load_rules(path: str | None) -> dict:
    rules = dict(DEFAULT_RULES)
    if path:
        with open(path, encoding="utf-8") as fh:
            rules.update(json.load(fh))
    return rules


def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"\*\*|__|`", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def unescape_md(t: str) -> str:
    return re.sub(r"\\([\\\[\]#*_.\-`>()])", r"\1", t)


def words(s: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9$%£+#./'’–-]+", s)


def digits_in(s: str) -> set[str]:
    s = s.lower()
    for w, d in NUM_WORDS.items():
        s = re.sub(rf"\b{w}\b", d, s)
    return {m.replace(",", "") for m in re.findall(r"\d[\d,]*(?:\.\d+)?", s)}


def parse_cv(md: str, section_aliases: dict | None = None) -> dict:
    """Name, contact lines, headline, summary, sections, roles with bullets."""
    cv = {"name": "", "contact": [], "headline": "", "summary": "", "skills": [],
          "roles": [], "education": [], "headings": [], "raw": md}
    section = None
    role = None
    pre: list[str] = []
    for raw in md.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("### "):
            role = {"title": s[4:].strip(), "bullets": []}
            if section_kind(section or "", section_aliases) == "experience":
                cv["roles"].append(role)
            continue
        if s.startswith("## "):
            section = s[3:].strip().lower()
            cv["headings"].append(section)
            role = None
            continue
        if s.startswith("# "):
            cv["name"] = s[2:].strip()
            section = "header"
            continue
        if section == "header":
            pre.append(s)
            continue
        if s.startswith(("- ", "* ")):
            b = s[2:].strip()
            kind = section_kind(section or "", section_aliases)
            if kind == "experience" and role is not None:
                role["bullets"].append(b)
            elif kind == "skills":
                cv["skills"].append(b)
            elif kind == "education":
                cv["education"].append(b)
            continue
        if section_kind(section or "", section_aliases) == "skills":
            cv["skills"].append(s)
    for s in pre:
        if s.startswith("*") and s.endswith("*") and len(s) > 2 and not cv["headline"]:
            cv["headline"] = s.strip("*").strip()
        elif "@" in s and not cv["summary"]:
            cv["contact"].append(s)
        elif not cv["headline"] and not cv["summary"] and not cv["contact"]:
            cv["contact"].append(s)
        else:
            cv["summary"] = (cv["summary"] + " " + s).strip()
    return cv


def parse_bank(text: str) -> dict[str, str]:
    """Parse the evidence bank (cv-copy.md) into {id: text}. An id line is `[exp-1-b3]`."""
    lines = unescape_md(text).splitlines()
    out: dict[str, str] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^\s*\[((?:exp|ev)-[\w-]+|candidate\.headline|summary)\]\s*$", lines[i])
        if m:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                out[m.group(1)] = lines[j].strip()
            i = j
        i += 1
    return out


def parse_lane_summaries(text: str) -> dict[str, str]:
    lines = unescape_md(text).splitlines()
    out = {}
    for i, line in enumerate(lines):
        m = re.match(r"^\s*\[SUMMARY-([A-Z0-9_-]+)\]\s*$", line)
        if m:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                out[m.group(1)] = lines[j].strip()
    return out


def _best_ratio(needle: str, hay: str) -> float:
    if not needle or not hay:
        return 0.0
    n = len(needle)
    best = 0.0
    step = max(1, n // 4)
    for i in range(0, max(1, len(hay) - n + 1), step):
        r = SequenceMatcher(None, needle, hay[i:i + n]).ratio()
        if r > best:
            best = r
            if best >= 0.97:
                break
    return best


# -- part 1: requirement coverage -------------------------------------------

def requirement_coverage(reqs: list[dict], cv_norm: str, zone_norm: str) -> dict:
    rows, errors = [], []
    tot_all = tot_supported = got = unsupported_w = 0.0
    zone_total = zone_hit = 0.0
    for r in reqs:
        tier = (r.get("tier") or "important").lower()
        if tier == "logistics":
            rows.append({**r, "weight": 0, "score": None, "verified": None, "counted": False})
            continue
        w = float(r["weight"]) if "weight" in r else WEIGHTS.get(tier, 2.0)
        status = (r.get("status") or "gap").lower()
        supportable = r.get("supportable", True)
        ev = r.get("evidence") or ""
        verified = None
        if status in ("covered", "partial"):
            if not ev.strip():
                errors.append(f"{r.get('id')}: status {status} but no evidence snippet")
                status, verified = "gap", False
            else:
                verified = norm(ev) in cv_norm or _best_ratio(norm(ev), cv_norm) >= 0.92
                if not verified:
                    errors.append(f"{r.get('id')}: cited evidence not found in the CV: {ev[:80]!r}")
                    status = "gap"
        if status == "gap" and not supportable and not (r.get("reason") or "").strip():
            errors.append(f"{r.get('id')}: marked unsupported with no reason naming the evidence-bank fact")
            supportable = True  # an unexplained gap counts against the candidate
        score = STATUS_SCORE[status]
        tot_all += w
        got += w * score
        if supportable:
            tot_supported += w
        else:
            unsupported_w += w
        if tier == "essential":
            zone_total += w
            if status in ("covered", "partial") and verified and norm(ev) in zone_norm:
                zone_hit += w * score
        rows.append({**r, "tier": tier, "weight": w, "status": status, "score": score,
                     "verified": verified, "supportable": supportable, "counted": True})
    sup_got = sum(x["weight"] * x["score"] for x in rows if x.get("counted") and x.get("supportable"))
    return {
        "rows": rows, "errors": errors,
        "supported_coverage": round((sup_got / tot_supported if tot_supported else 1.0) * 100, 1),
        "overall_coverage": round((got / tot_all if tot_all else 1.0) * 100, 1),
        "total_weight": tot_all, "unsupported_weight": unsupported_w,
        "unsupported_share": round(unsupported_w / tot_all * 100, 1) if tot_all else 0.0,
        "low_fit": bool(tot_all and unsupported_w / tot_all > LOW_FIT_UNSUPPORTED_SHARE),
        "lead_zone_essential_pct": round(zone_hit / zone_total * 100, 1) if zone_total else 100.0,
    }


# -- part 2: formatting and language ----------------------------------------

def _term_re(term: str) -> str:
    return r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])"


def formatting_and_language(cv: dict, lane: str | None, lane_summaries: dict, rules: dict) -> dict:
    blockers: list[str] = []
    warnings: list[str] = []
    raw = cv["raw"]
    low = raw.lower()

    if EM_DASH in raw:
        blockers.append("em dash (U+2014) present")
    for ch in DECORATIVE:
        if ch in raw:
            blockers.append(f"decorative separator or symbol present: {ch!r}")
    if "\t" in raw or re.search(r"^\s*\|.*\|\s*$", raw, re.M):
        blockers.append("table or tab layout present")
    kinds = {section_kind(x, rules.get("section_aliases")) for x in cv["headings"]}
    for h in rules.get("required_headings") or STANDARD_HEADINGS:
        if h in SECTION_WORDS and h not in kinds:
            blockers.append(f"missing standard section: {h}")
        elif h not in SECTION_WORDS and not any(h.lower() in x for x in cv["headings"]):
            blockers.append(f"missing required section: {h}")
    if not re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw):
        blockers.append("no parseable email")
    if not re.search(r"\+?\d[\d\s]{8,}", " ".join(cv["contact"])):
        warnings.append("no phone number in the contact block")

    n_words = len(words(raw))
    max_words = int(rules.get("max_words", 1100))
    if n_words > max_words:
        blockers.append(f"too long: {n_words} words (two pages maximum, about {max_words})")
    elif n_words < 450:
        warnings.append(f"short: {n_words} words; two pages preferred when there is relevant evidence")
    elif n_words > max_words - 100:
        warnings.append(f"long: {n_words} words; check it still fits two pages")

    lo, hi = rules.get("summary_words", [50, 65])
    sw = len(words(cv["summary"]))
    if sw > hi:
        blockers.append(f"summary is {sw} words (maximum {hi})")
    elif sw < lo:
        warnings.append(f"summary is {sw} words (standard is {lo} to {hi})")
    if lane and lane in lane_summaries and norm(cv["summary"]) != norm(lane_summaries[lane]):
        warnings.append(f"summary differs from the {lane} lane text (allowed only where the standard permits)")

    for p in BANNED_PHRASES + list(rules.get("extra_banned_phrases", [])):
        if re.search(rf"(?<![a-z]){re.escape(p.lower())}", low):
            blockers.append(f"banned phrase: {p}")
    for bc in rules.get("barred_claims", []):
        if re.search(bc["pattern"], low, re.I):
            blockers.append(f"permanently barred claim: {bc.get('label', bc['pattern'])}")
    for term in rules.get("not_held", []):
        if re.search(_term_re(term), low):
            blockers.append(f"skill the candidate does not hold appears in the CV: {term}")
    for term in rules.get("unverified", []):
        if re.search(_term_re(term), low):
            blockers.append(f"skill not found in the evidence bank (confirm with the candidate first): {term}")

    for ln in [cv["summary"]] + [b for r in cv["roles"] for b in r["bullets"]]:
        if FIRST_PERSON.search(ln):
            blockers.append(f"first person in summary or bullet: {ln[:70]!r}")
            break

    if str(rules.get("spelling_locale", "en-GB")).lower().startswith("en-gb"):
        for m in US_SPELLING.finditer(raw):
            w = m.group(0).lower()
            if re.search(r"(?:iz(?:e|ed|es|ing|ation|ations)|yz\w*)$", w) or w in US_WORDS:
                warnings.append(f"US spelling: {m.group(0)}")

    tech_terms = NAMED_HINT_BASE + list(rules.get("named_term_hints", [])) + list(rules.get("tech_hint_terms", []))
    tech_re = re.compile(r"\b(" + "|".join(re.escape(t) for t in tech_terms) + r")\b")
    openers: dict[str, int] = {}
    for r in cv["roles"]:
        for b in r["bullets"]:
            lw = b.lower()
            if any(lw.startswith(w) for w in WEAK_OPENERS):
                warnings.append(f"weak opener: {b[:60]!r}")
            first = re.match(r"[A-Za-z]+", b)
            if first:
                openers[first.group(0).lower()] = openers.get(first.group(0).lower(), 0) + 1
            if len(words(b)) > 42:
                warnings.append(f"bullet over 42 words (one idea per bullet): {b[:60]!r}")
            if not re.search(r"\d", b) and not tech_re.search(b):
                warnings.append(f"bullet has no number or named technology/customer: {b[:60]!r}")
    for v, n in openers.items():
        if n > 2:
            warnings.append(f"verb variety: '{v}' opens {n} bullets")

    for idx, r in enumerate(cv["roles"]):
        n = len(r["bullets"])
        if idx == 0 and (n < 4 or n > 7):
            warnings.append(f"first (most relevant) role has {n} bullets; standard is 5 to 7")
        elif idx > 0 and n > 5:
            warnings.append(f"role '{r['title'][:40]}' has {n} bullets; standard is 2 to 5 for earlier roles")
        if n == 0:
            warnings.append(f"role '{r['title'][:40]}' has no bullets")
    if not cv["summary"] and rules.get("summary_required", True):
        blockers.append("no professional summary found after the contact block")
    if not cv["skills"] and "skills" in (rules.get("required_headings") or STANDARD_HEADINGS):
        blockers.append("no skills content found")
    return {"blockers": sorted(set(blockers)), "warnings": sorted(set(warnings)),
            "word_count": n_words, "summary_words": sw}


# -- part 3: keyword coverage (informational) --------------------------------

def jd_terms(jd: str, extra_terms: list | None = None) -> dict[str, float]:
    weights: dict[str, float] = {}
    section = "body"
    for line in jd.splitlines():
        s = line.strip()
        if not s:
            continue
        if len(s) < 80 and not s.endswith("."):
            if DESIRABLE_HEADINGS.search(s):
                section = "desirable"
            elif ESSENTIAL_HEADINGS.search(s):
                section = "essential"
        w = {"essential": 3.0, "desirable": 1.0, "body": 1.5}[section]
        low = s.lower()
        for t in TERM_BANK + [x.lower() for x in (extra_terms or [])]:
            if re.search(_term_re(t), low):
                weights[t] = max(weights.get(t, 0.0), w)
    for t in list(weights):
        if t.endswith("s") and t[:-1] in weights:
            weights.pop(t, None)
    return weights


def keyword_report(cv_text: str, jd: str, bank_text: str, extra_terms: list | None = None) -> dict:
    weights = jd_terms(jd, extra_terms)
    cvl, bankl = cv_text.lower(), bank_text.lower()
    matched, missing, stuffing = [], [], []
    for t, w in weights.items():
        n = len(re.findall(_term_re(t), cvl))
        if n:
            matched.append(t)
            if n > 4:
                stuffing.append((t, n))
        else:
            missing.append({"term": t, "weight": w,
                            "in_evidence_bank": bool(bankl and re.search(_term_re(t), bankl))})
    tw = sum(weights.values()) or 1.0
    mw = sum(weights[t] for t in matched)
    return {"weighted_keyword_coverage": round(100 * mw / tw, 1), "terms": len(weights),
            "matched": len(matched), "missing": missing, "stuffing": stuffing}


# -- part 4: rewrite audit ---------------------------------------------------

ENTITY = re.compile(r"\b[A-Z][A-Za-z0-9]*(?:[.\-/][A-Za-z0-9]+)*\b")
ENTITY_SKIP = {"I", "A", "The", "And", "At", "In", "On", "To", "For", "With", "Of", "By", "As", "Its", "Their"}


def rewrite_audit(cv: dict, sources: dict, bank: dict, lane: str | None, rules: dict) -> dict:
    blockers, warnings, table = [], [], []
    by_text = {norm(b["text"]): b for b in sources.get("bullets", [])}
    lane_only = {k.upper(): set(v) for k, v in rules.get("lane_only_ids", {}).items()}
    lane_pats = {k.upper(): v for k, v in rules.get("lane_only_patterns", {}).items()}
    cur = (lane or "").upper()
    for r in cv["roles"]:
        for b in r["bullets"]:
            entry = by_text.get(norm(b))
            if entry is None:
                blockers.append(f"bullet has no entry in sources.json (cannot verify it against the bank): {b[:60]!r}")
                continue
            ids = entry.get("src", [])
            missing_ids = [i for i in ids if bank and i not in bank]
            if missing_ids:
                blockers.append(f"unknown bank id(s) {missing_ids} cited for: {b[:50]!r}")
                continue
            for owner, owned in lane_only.items():
                if cur != owner and owned & set(ids):
                    blockers.append(f"{owner}-lane-only bullet {sorted(owned & set(ids))} used in a {cur or 'unlaned'} CV")
            for owner, pats in lane_pats.items():
                if cur != owner:
                    for p in pats:
                        if re.search(p["pattern"], b, re.I):
                            blockers.append(f"'{p.get('label', p['pattern'])}' is {owner}-lane only")
            src_text = " ".join(bank.get(i, "") for i in ids) if bank else ""
            if not src_text:
                warnings.append(f"could not resolve sources for: {b[:50]!r}")
                continue
            verbatim = norm(b) == norm(src_text) or any(norm(b) == norm(bank.get(i, "")) for i in ids)
            extra = sorted(digits_in(b) - digits_in(src_text))
            if extra:
                blockers.append(f"number(s) {extra} not in sources {ids} for: {b[:60]!r}")
            ents = [m.group(0) for m in ENTITY.finditer(b)
                    if m.start() != 0 and m.group(0) not in ENTITY_SKIP and m.group(0).lower() not in src_text.lower()]
            if ents:
                warnings.append(f"name(s) {sorted(set(ents))} not in sources {ids} for: {b[:50]!r}")
            table.append({"status": "verbatim" if verbatim else "rewritten", "src": ids,
                          "original": "" if verbatim else src_text, "cv": b})
    return {"blockers": blockers, "warnings": warnings, "table": table}


# -- orchestration -----------------------------------------------------------

def zone_text(cv: dict) -> str:
    parts = [cv["headline"], cv["summary"]] + cv["skills"][:2]
    if cv["roles"]:
        parts += cv["roles"][0]["bullets"][:2]
    return norm(" ".join(parts))


def run(a) -> dict:
    rules = load_rules(a.rules)
    cv_md = open(a.cv, encoding="utf-8", errors="ignore").read()
    jd = open(a.jd, encoding="utf-8", errors="ignore").read()
    reqs = json.load(open(a.requirements, encoding="utf-8")) if a.requirements else []
    sources = json.load(open(a.sources, encoding="utf-8")) if a.sources else {"bullets": []}
    bank_text = open(a.bank, encoding="utf-8", errors="ignore").read() if a.bank else ""
    bank = parse_bank(bank_text) if bank_text else {}
    lane_summaries = parse_lane_summaries(open(a.lanes, encoding="utf-8", errors="ignore").read()) if a.lanes else {}

    cv = parse_cv(cv_md, rules.get("section_aliases"))
    cv_norm = norm(re.sub(r"^#+ ", "", cv_md, flags=re.M))
    cov = requirement_coverage(reqs, cv_norm, zone_text(cv)) if reqs else None
    fmt = formatting_and_language(cv, a.lane, lane_summaries, rules)
    kw = keyword_report(cv_md, jd, bank_text, rules.get("keyword_bank"))
    audit = (rewrite_audit(cv, sources, bank, a.lane, rules) if (sources.get("bullets") or bank)
             else {"blockers": [], "warnings": [], "table": []})

    blockers = fmt["blockers"] + audit["blockers"]
    warnings = fmt["warnings"] + audit["warnings"]
    gate_cov = bool(cov) and cov["supported_coverage"] >= GATE * 100 and not cov["errors"]
    if cov is None:
        blockers.append("no requirements map supplied: coverage cannot be scored")
    if cov and cov["errors"]:
        blockers.extend(f"requirements map: {e}" for e in cov["errors"])
    if cov and cov["lead_zone_essential_pct"] < 50:
        warnings.append(f"lead-evidence test: only {cov['lead_zone_essential_pct']}% of essential-requirement weight "
                        "is evidenced in the first screen (headline, summary, first skills, first two bullets); "
                        "reorder so the strongest evidence comes first")
    verdict = "PASS" if (gate_cov and not blockers) else "FAIL"
    return {"verdict": verdict, "coverage": cov, "format": fmt, "keywords": kw, "audit": audit,
            "blockers": blockers, "warnings": warnings, "gate_coverage_ok": gate_cov}


def render(r: dict, title: str) -> str:
    bar = "=" * 68
    o = [bar, f"CV QUALITY REPORT: {title}", bar]
    cov = r["coverage"]
    if cov:
        o += [f"REQUIREMENT COVERAGE (gate, target >= {int(GATE * 100)}% of supportable weight)",
              f"  Supported coverage : {cov['supported_coverage']}%",
              f"  Overall coverage   : {cov['overall_coverage']}% (all requirements, including genuine gaps)",
              f"  Unsupported weight : {cov['unsupported_share']}% of total"
              + ("  LOW FIT, REVIEW BEFORE APPLYING" if cov["low_fit"] else ""),
              f"  Lead-evidence test : {cov['lead_zone_essential_pct']}% of essential weight in the first screen",
              "", "  Requirement map:"]
        for x in cov["rows"]:
            if not x.get("counted", True):
                o.append(f"    [logistics] {x.get('id')}: {x.get('text', '')[:70]} (not scored)")
                continue
            sup = "" if x.get("supportable", True) else " UNSUPPORTED"
            o.append(f"    [{x['tier'][:3]} x{x['weight']:g}] {x.get('id')} {x['status'].upper()}{sup}: {x.get('text', '')[:70]}")
            if x["status"] in ("covered", "partial") and x.get("evidence"):
                o.append(f"        evidence: {x['evidence'][:110]}")
            if x["status"] == "gap" and (x.get("reason") or x.get("note")):
                o.append(f"        integrity note: {(x.get('reason') or x.get('note'))[:140]}")
        o.append("")
    f = r["format"]
    o += ["FORMATTING AND LANGUAGE (gate)",
          f"  Words: {f['word_count']}   Summary words: {f['summary_words']}",
          f"  Blockers: {len(r['blockers'])}   Warnings: {len(r['warnings'])}"]
    o += [f"  BLOCKER: {b}" for b in r["blockers"]]
    o += [f"  warning: {w}" for w in r["warnings"]]
    k = r["keywords"]
    o += ["", "KEYWORD COVERAGE (informational, never a gate)",
          f"  Weighted keyword coverage: {k['weighted_keyword_coverage']}% ({k['matched']}/{k['terms']} terms)"]
    mk = [m["term"] for m in k["missing"] if m["in_evidence_bank"]]
    mn = [m["term"] for m in k["missing"] if not m["in_evidence_bank"]]
    if mk:
        o.append("  Missing but supported by the evidence bank (include only if it reads naturally): " + ", ".join(mk))
    if mn:
        o.append("  Missing with no evidence (leave out): " + ", ".join(mn))
    if k["stuffing"]:
        o.append("  Possible keyword stuffing: " + ", ".join(f"{t} x{n}" for t, n in k["stuffing"]))
    table = r["audit"]["table"]
    rewritten = [x for x in table if x["status"] == "rewritten"]
    o += ["", f"REWRITE AUDIT ({len(table)} bullets mapped, {len(rewritten)} rewritten)"]
    for x in rewritten:
        o += [f"  sources {x['src']}", f"    was: {x['original'][:200]}", f"    now: {x['cv'][:200]}"]
    o += [bar, f"VERDICT: {r['verdict']}"]
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", required=True)
    ap.add_argument("--jd", required=True)
    ap.add_argument("--requirements")
    ap.add_argument("--sources")
    ap.add_argument("--bank")
    ap.add_argument("--rules", help="cv_rules.json written by cueversa:setup")
    ap.add_argument("--lanes")
    ap.add_argument("--lane", help="a lane key from cv-lanes.md, e.g. CLINICAL, SOLUTIONS, DEFAULT")
    ap.add_argument("--title", default="tailored CV")
    ap.add_argument("--report")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = run(a)
    print(json.dumps(r, indent=2, default=str) if a.json else render(r, a.title))
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(render(r, a.title) + "\n")
    sys.exit(0 if r["verdict"] == "PASS" else 2)


if __name__ == "__main__":
    main()
