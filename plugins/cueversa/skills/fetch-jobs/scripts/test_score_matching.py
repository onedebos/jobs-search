#!/usr/bin/env python3
"""Regression cases for score.py's skill matcher. Run: python3 test_score_matching.py

The matcher used whole-string containment, so a JD saying "REST API integrations"
scored zero against a profile listing "REST / JSON APIs". That produced
skills_match 0.0 on plainly strong roles, and rewarded restating the profile's
own wording, which is how a run can inflate its own Fit Score. Observed
2026-09-18 on the Wise Solutions Engineering Lead posting.
"""
import sys
import json, subprocess, os
from score import _matches, _norm_tokens, _skills_match

POOL = [
    "AWS (ECS, ALB, API Gateway)", "Terraform / IaC", "REST / JSON APIs",
    "Solutions architecture & partner integration design", "SDK design & launch",
    "Developer / API documentation", "Payments / fintech infrastructure",
    "Community management (Discord, Telegram)", "Python", "TypeScript",
    "Technical sales cycles & discovery", "API security & least-privilege design",
    "cross-border payments", "webhooks", "idempotency", "GraphQL", "RAG",
    "LLM agent workflows", "evaluation frameworks", "prompt engineering",
]

SHOULD_MATCH = [
    ("REST API integrations", "JD wording vs 'REST / JSON APIs'"),
    ("RESTful APIs", "adjective form of the same thing"),
    ("Python", "exact"),
    ("Terraform", "subset of 'Terraform / IaC'"),
    ("experience with webhooks", "stopwords stripped"),
    ("GraphQL APIs", "superset of a listed skill"),
    ("prompt engineering", "exact multi-word"),
    ("building evaluation frameworks", "stopwords plus exact phrase"),
    ("cross border payment", "punctuation and plural differences"),
]

SHOULD_NOT_MATCH = [
    ("project management", "must not match 'Community management' on one shared word"),
    ("OAuth2", "genuinely absent from the profile"),
    ("Kubernetes operators", "genuinely absent"),
    ("Salesforce Flow", "genuinely absent"),
    ("microservice architecture", "shares only 'architecture' with solutions architecture"),
    ("veterinary science", "unrelated"),
]


PROFILE = {"skills": POOL, "known_gaps": []}

JD = ("Have previously worked with external parties to deliver technical projects "
      "with REST API integrations. Experience building and designing scalable systems "
      "within a microservice architecture. Have a strong product mindset.")


def provenance_cases():
    """The gate that stops a caller feeding the scorer its own answer key."""
    out = []
    # Quoted from the JD: every phrase verifies, so none is dropped.
    honest, flags = _skills_match(
        {"jd_must_haves": ["REST API integrations", "microservice architecture",
                           "product mindset"], "jd_text": JD}, PROFILE)
    out.append(("honest extraction keeps its phrases",
                not any("UNVERIFIED" in f for f in flags)))
    # Copied from profile.skills: none appears in the JD, so all are dropped.
    gamed, gflags = _skills_match(
        {"jd_must_haves": ["SDK design & launch", "cross-border payments",
                           "partner payout APIs"], "jd_text": JD}, PROFILE)
    out.append(("gamed extraction is caught",
                any("FAILED PROVENANCE" in f for f in gflags)))
    out.append(("gaming scores no better than honesty", gamed <= honest))
    out.append(("wholesale failure is not the generous placeholder", gamed == 0.0))
    # Sentence-final punctuation must not fail a phrase that is really there.
    _, pflags = _skills_match(
        {"jd_must_haves": ["product mindset"], "jd_text": "Have a strong product mindset."},
        PROFILE)
    out.append(("trailing full stop does not break provenance",
                not any("UNVERIFIED" in f for f in pflags)))
    # No jd_text at all: scored, but flagged as unauditable.
    _, nflags = _skills_match({"jd_must_haves": ["Python"]}, PROFILE)
    out.append(("missing jd_text is flagged as unverified",
                any("not supplied" in f for f in nflags)))
    return out


def main():
    fails = 0
    print("SHOULD MATCH")
    for phrase, why in SHOULD_MATCH:
        ok = _matches(phrase, POOL)
        fails += not ok
        print("  %s %-34s %s" % ("PASS" if ok else "FAIL", phrase, why))
    print("\nSHOULD NOT MATCH")
    for phrase, why in SHOULD_NOT_MATCH:
        ok = not _matches(phrase, POOL)
        fails += not ok
        print("  %s %-34s %s" % ("PASS" if ok else "FAIL", phrase, why))
    print("\nPROVENANCE GATE")
    for name, ok in provenance_cases():
        fails += not ok
        print("  %s %s" % ("PASS" if ok else "FAIL", name))
    print("\n%d case(s) failed" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
