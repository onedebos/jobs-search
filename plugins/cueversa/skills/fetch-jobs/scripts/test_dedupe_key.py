#!/usr/bin/env python3
"""Regression cases for dedupe_key.py. Run: python3 test_dedupe_key.py

Every case here is a real shape seen on this board. The first two are the live
miss that motivated the file: a duplicate that survived every dedupe pass and
was packed a second time.
"""
import sys
from dedupe_key import classify

CASES = [
    ("comma against hyphen, the live miss",
     {"company": "Cognition", "role": "AI Forward Deployed Engineer, London"},
     [{"id": "A", "company": "Cognition", "role": "AI Forward Deployed Engineer - London", "status": "Applied"}],
     "duplicate"),
    ("employer descriptor differs and the old card has no JD URL",
     {"company": "Cognition AI", "role": "AI Forward Deployed Engineer",
      "jd_url": "https://www.linkedin.com/jobs/view/123/"},
     [{"id": "A", "company": "Cognition", "role": "AI Forward-Deployed Engineer", "status": "Applied"}],
     "duplicate"),
    ("same employer, genuinely different roles",
     {"company": "Databricks", "role": "AI Forward Deployed Engineer"},
     [{"id": "B", "company": "Databricks", "role": "Sr. Solutions Engineer", "status": "Backlog"}],
     "new"),
    ("a level difference is a human call, never a silent collapse",
     {"company": "AWS", "role": "Senior Solutions Architect"},
     [{"id": "C", "company": "AWS", "role": "Solutions Architect", "status": "Identified"}],
     "suspect"),
    ("legal suffix and arrangement noise",
     {"company": "Stripe, Inc.", "role": "Solutions Engineer (Remote, UK)"},
     [{"id": "D", "company": "Stripe", "role": "Solutions Engineer", "status": "Applied"}],
     "duplicate"),
    ("different employers, identical title",
     {"company": "Postman", "role": "Enterprise Solutions Engineer"},
     [{"id": "E", "company": "Checkout.com", "role": "Enterprise Solutions Engineer", "status": "Applied"}],
     "new"),
    ("requisition id noise",
     {"company": "IFS", "role": "Forward Deployed Engineer (Req #44219)"},
     [{"id": "F", "company": "IFS", "role": "Forward Deployed Engineer", "status": "Ready to Apply"}],
     "duplicate"),
    ("same URL, differently scraped titles",
     {"company": "Wiz", "role": "Solutions Engineer",
      "jd_url": "https://WWW.linkedin.com/jobs/view/999/?refId=x"},
     [{"id": "G", "company": "Wiz Inc", "role": "SE, Commercial",
       "jd_url": "https://www.linkedin.com/jobs/view/999", "status": "Closed"}],
     "duplicate"),
    ("a token-subset employer name must not collapse unrelated companies",
     {"company": "Apollo", "role": "Solutions Engineer"},
     [{"id": "H", "company": "Apollo Global Management", "role": "Portfolio Analyst", "status": "Applied"}],
     "new"),
    ("unrelated older cards at the same employer stay separate",
     {"company": "IFS", "role": "Forward Deployed Engineer"},
     [{"id": "I", "company": "IFS", "role": "Technical Account Manager", "status": "Backlog"}],
     "new"),
]


def main():
    failures = 0
    for name, candidate, cards, expected in CASES:
        verdict, _card, why = classify(candidate, cards)
        ok = verdict == expected
        failures += not ok
        print("%s %s -> %s (%s)" % ("PASS" if ok else "FAIL", name, verdict, why))
    print("\n%d case(s) failed" % failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
