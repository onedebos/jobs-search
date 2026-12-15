# Cueversa CV writing standard

Tailoring may **select, rewrite and reorder**. It may never **invent**.

## 0. The fact lock

- Every claim in a CV traces to a bullet id in the evidence bank (`cv-copy.md`)
  or to the answer bank. Rewriting changes wording, emphasis and order, not facts.
- Every number in a rewritten bullet appears in its source bullet(s). Never round
  up, merge or restate a figure more impressively.
- Never add a technology, employer, customer, metric, scope or title the bank
  does not contain. Skills listed in `cv_rules.json` as `unverified` stay out
  until the user confirms them.
- Claims in `cv_rules.json` `barred_claims` are never reinstated.
- Bullets listed under `lane_only_ids` appear only on CVs for that lane.
- Job titles are as the master CV states them.
- If a JD needs something the bank lacks, record it as a gap with an integrity
  note. Do not write it into the CV.

## 1. Language and tone

- Spelling follows `cv_rules.spelling_locale` (en-GB by default: organised,
  programme, optimise, analyse).
- No first person. Never "I", "my", "me", "we", "our".
- Plain, specific, human: what was built, for whom, with what, and what changed.
- Banned: mission-critical, at scale, enterprise-grade, highly available, robust,
  seamless, spearheaded, first-class, cutting-edge, world-class, best-in-class,
  passionate, results-driven, dynamic, synergy, leverage (as a verb), innovative,
  rockstar, ninja, game-changing, holistic, proven track record, go-getter,
  detail-oriented, plus anything in `cv_rules.extra_banned_phrases`.
- No decorative separators, arrows, emoji, pipes in headlines, symbol bullets,
  tables, columns or icons. No em dashes. En dashes are fine in ranges.
- Do not stuff keywords. A term appears where there is evidence for it.

## 2. Headline and summary

- Headline: one clean role title in plain words, no pipes.
- Summary: choose exactly ONE lane from how the job operates (not its industry)
  and use that lane's summary from `cv-lanes.md`, 50 to 65 words. Light tailoring
  is allowed: reorder, or swap in a named customer or technology the bank
  supports and the JD asks for. Never mix lanes. Never write new lane text: a new
  lane opener needs the user's approval through `cueversa:setup`.
- Lanes are the user's own, defined in setup from their field (for example
  CLINICAL and EDUCATOR for a nurse educator; BRAND and GROWTH for a marketer;
  FDE and SOLUTIONS for a technical customer-facing engineer). Each lane is a
  distinct way of presenting the same evidence for a distinct kind of job.
  DEFAULT always exists for mixed roles.
- Route on what the job actually does day to day, read from the JD's verbs and
  responsibilities, never on its industry or a single strong domain.

## 3. Experience bullets

Action verb + specific technical work + context or customer + concrete outcome.

- Varied past-tense openers; no more than two bullets in one role start with the
  same verb.
- One idea per bullet, one to two lines, naming the actual tools, systems,
  methods, settings, clients, patients, pupils, budgets or programmes the bank
  names. "Worked on projects" is never specific enough in any field.
- Outcome last, only from the bank.
- Budget: 5 to 7 bullets for the most recent relevant role, 2 to 5 for other
  relevant recent roles, 1 to 2 for older ones; omit the irrelevant.

## 4. Whole-CV tailoring

- Lead with the most relevant experience. Within each role, order bullets by
  relevance to the essential requirements. The first screen (headline, summary,
  first skills line, first two bullets) must evidence most essential
  requirements.
- Roles stay reverse-chronological, but space follows relevance.

## 5. Skills section and field sections

Plain text categories, one line each, only items the bank or answer bank
evidences, ordered by relevance to the JD. Categories follow the field: for
example "Clinical skills; Systems; Languages" for a nurse, "Channels and tools;
Analytics; Content" for a marketer, "Languages and frameworks; Cloud and
infrastructure; Data" for an engineer. Never list anything in
`cv_rules.not_held`.

Section names and order follow the field pack's `cv_norms` and
`cv_rules.required_headings`: professional registration near the top for
regulated professions, qualifications as their own section in finance and law,
publications and grants for academia, selected work or a portfolio link for
creative roles.

## 5a. Regional conventions

Follow the user's country, set in setup: UK and Irish CVs carry no photo, date
of birth or marital status and run one to two pages; US resumes are usually one
page early-career and say "resume"; many continental European and some Asian,
African and Middle Eastern employers expect more personal detail, which the user
decides. Academic CVs have no page limit. Public-sector applications often want
statements against criteria rather than a CV; those go in the pack as a separate
draft, never invented.

## 6. Checklist before saving

1. One to two pages, roughly 450 to 800 words of body text.
2. One lane; headline and summary match it; summary 50 to 65 words.
3. No banned phrase, separator, em dash, table or column.
4. Every bullet traces to bank ids in `sources.json`; every number appears in its
   source; no unsupported technology.
5. Lane-only material only in its lane.
6. Strongest evidence for the essential requirements is in the first screen.
7. Varied verbs; no vague bullet; the specific tools, settings and clients named.
8. Supported requirement coverage at least 85%, evidence verified in the CV text,
   gaps recorded with integrity notes.
9. Contact block parseable; a phone number only if the master holds one.
10. Reads as written by an experienced professional in the field, not assembled from keywords.

## 7. Scoring (cv_quality.py)

1. Extract the JD's requirements. Tier each essential (3), important (2),
   desirable (1) or logistics (not scored). Map each to a verbatim CV snippet as
   covered (1), partial (0.5) or gap (0). Mark genuinely bank-unsupportable gaps
   `"supportable": false` with a reason naming the fact. Save `requirements.json`.
2. Save `sources.json`: every CV bullet with the bank ids it came from.
3. Run:

```
python3 scripts/cv_quality.py --cv CV.md --jd JD.txt --requirements requirements.json \
  --sources sources.json --bank cv-copy.md --rules cv_rules.json \
  --lanes cv-lanes.md --lane <LANE> --report ATS_Report.txt
```

Iterate the CV, never the scorer, until PASS. More than 40% of requirement
weight unsupported reports LOW FIT: record it on the card and do not promote on
score alone. The was/now table in `ATS_Report.txt` is the audit trail for every
rewritten bullet. Put the supported coverage percentage in the card Notes.
