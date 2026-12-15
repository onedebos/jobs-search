# Dedupe: deciding whether a role is already on the board

Dedupe is not a tidiness rule. It is the only thing standing between the user and
a second application to a role they have already applied to, under their own
name, to the same recruiter. Get it wrong in the lenient direction and they look
disorganised to an employer they wanted. Get it wrong in the strict direction and
a real role silently disappears. Both failures have happened on this board.

## Why prose matching is not enough

An Applied card titled `AI Forward Deployed Engineer, London` did not match an
Identified card titled `AI Forward Deployed Engineer - London`. The only
difference was a comma against a hyphen, and the Applied card carried no JD URL
to fall back on. The duplicate survived every dedupe pass and was packed a
second time. Separately, a reconciliation pass found 7 of 12 `Ready to Apply`
cards had already been applied to, because submissions had not written back.

So: **never eyeball two titles and decide.** Use the bundled script.

## The script

`scripts/dedupe_key.py` is the single source of truth for what counts as the
same role. Import it, or pipe JSON through it:

```bash
echo '{"candidate": {...}, "cards": [...]}' | python3 scripts/dedupe_key.py
```

```python
from dedupe_key import classify, card_key, url_key, is_hard_stop
verdict, card, why = classify(candidate, cards)
```

`scripts/test_dedupe_key.py` holds the regression cases, each one a real shape
from this board. Run it after touching the script. If a new duplicate slips
through in the wild, add it there as a case before fixing the logic.

## What it normalises

**Company.** Lowercased, accents stripped, every run of punctuation folded to a
single space, then trailing legal-entity suffixes removed, so `Stripe, Inc.` and
`Stripe` are one employer. Two employer names also match when one's tokens are a
subset of the other's, so `Cognition` and `Cognition AI` are one employer. A
subset match alone never decides a duplicate: the role test still has to agree,
which is what keeps `Apollo` and `Apollo Global Management` apart.

**Role.** Same folding, so a comma, a hyphen, an en dash and a slash are all just
a break. Then requisition ids and trailing location, arrangement and
gender-notation noise are dropped: `Solutions Engineer (Remote, UK)` and
`Solutions Engineer` are one role.

**Seniority is deliberately kept.** `Senior Solutions Architect` and
`Solutions Architect` at the same employer are different roles and must not
collapse. They come back as `suspect`, which is a human decision.

**URL.** Host without `www.` plus path, lowercased, trailing slash and query
string dropped. Two URLs that differ only by a tracking parameter are one URL.

## The three verdicts

| Verdict | Meaning | What to do |
|---|---|---|
| `duplicate` | Same role. URL matched, or company and role matched after normalisation, or same employer with title similarity at or above 0.90 | Do not create a card. Do not pack. Report it against the existing card id |
| `suspect` | Same employer, title similarity 0.72 to 0.89 | Never silently pass. See below |
| `new` | No match | Proceed normally |

## Handling `suspect`

A `suspect` is the case that produced the live miss, so it gets its own rule
rather than a default.

- If the matched card is at **Applied, Recruiter Call, Interview, Offer or
  Closed** (`is_hard_stop`), treat it as a duplicate: **do not pack and do not
  submit.** Name the matched card and its status in the report and move on. The
  cost of pausing a real role for a day is far below the cost of a second
  application to a live one.
- Otherwise create the card, set `Application Flags` to include
  `Possible duplicate`, and put the matched card's id, title and similarity score
  in Notes. It stays visible and a human settles it.

Never resolve a `suspect` by guessing, and never drop it with only a line in a
report. Reports are read once; boards are read for weeks.

## When the matched card has no JD URL

This is exactly the condition that let the live miss through, so it is handled
rather than assumed away. `classify` already falls back from URL to normalised
key to title similarity, in that order, so a missing URL degrades the check
instead of skipping it.

Alongside that, **backfill the gap**: whenever a run touches a card that has no
`JD URL` and the run knows the canonical URL, write it back to the card in the
same pass. A missing URL is a dedupe hole that stays open until someone fills it.

## Where this runs

**With Supabase connected, Supabase is the dedupe authority** and this script is
not used for the decision (see `../../../shared/supabase-layer.md`). This script
is the fallback when Supabase is not connected, and a cheap pre-filter on a
Notion snapshot.

In fallback mode it runs in three places, same script, no local variants:

1. **`fetch-jobs`** before creating any card.
2. **`apply-pack`** immediately before packing, against live board status.
3. **`apply`** step 2, immediately before each submission.

A bulk instruction such as "apply to everything" is never evidence that the roles
on that list are still un-applied-to. Status is re-read per role, every time.
