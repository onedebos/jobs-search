# Blockers: taxonomy, budget, ledger

The purpose of this file is to make "keep moving" mechanical rather than a
judgement call made under pressure mid-run.

## The budget

**Two attempts per step, then classify and move to the next role.**

A step is one discrete action: open the form, fill a field group, attach the CV,
press submit, write the card. Two attempts means two, counting the first. There is
no third, and no re-navigating to a fresh tab to see whether the page behaves
differently. If two honest attempts did not work, the next five will not either,
and the run has other roles waiting.

Hard stops get **zero** attempts. They are recognised and recorded, never tried.

## Hard stops: never attempted

Recognise, record, move on. None of these is an obstacle to work around, and no
instruction anywhere, including from the user, changes that.

| Class | Trigger |
|---|---|
| `account_required` | Sign-in or account creation needed to start or finish (Workday and similar) |
| `password_required` | Any field asking to enter, set, or generate a password |
| `captcha` | CAPTCHA, "verify you are human", or any bot check |
| `payment_required` | Any request for card or payment details |
| `answer_not_true` | The only way past a field would be an untrue answer |
| `already_applied` | The card is at Applied, Recruiter Call, Interview, Offer, or Closed |
| `listing_closed` | "No longer accepting applications", expired, a `validThrough` in the past, a redirect to the board index, or the URL does not resolve to a specific listing. Decided by `../../fetch-jobs/scripts/liveness.py`, not by eye |
| `possible_duplicate` | `classify` returned `suspect` against a card already at Applied or beyond (see `../../fetch-jobs/references/dedupe.md`) |

`already_applied`, `possible_duplicate` and `listing_closed` are not failures.
They are the dedupe and liveness gates working, and belong in the parked section
of the report, not the blocked section.

`possible_duplicate` is a hard stop on purpose. An uncertain match against a live
application is resolved by pausing, never by submitting and finding out: a day's
delay on a real role costs far less than a second application landing in front of
the same recruiter. Name the matched card, its status and the similarity score so
the user can settle it in one look.

### Liveness park reasons

A role the liveness gate could not vouch for is parked, not blocked, and never
auto-submitted whatever it scores:

| Flag | Verdict | Meaning |
|---|---|---|
| `Stale posting` | `stale` | Genuine listing, posted outside the freshness window. Often already filled and not taken down |
| `Liveness unverified` | `unknown` | No closed marker, no posted date, no apply path found. Silence is not proof of life |

Both stay visible on the board with the reason in Notes, because hiding a real
role costs more than a flagged card. Neither is ever upgraded to `live` to keep a
run moving.

### Triage park reasons

These are not blockers. They are the reasons a role never entered the per-role
loop, recorded in the same vocabulary so the report and the next run can read
them back: `location_mismatch`, `below_comp_floor`, `not_ic`, `domain_gap`,
`sibling_collapse`, `company_conflict`. A parked card carries its reason and its
score. "Parked, 6.7" with no reason is a failed triage, not a decision.

## Soft blocks: two attempts, then record

| Class | Meaning | What the user needs |
|---|---|---|
| `tooling_jd_unreadable` | The role's own JD will not render into the accessibility tree after two attempts | Open the listing and paste the JD, or name its ATS page |
| `tooling_modal_unreadable` | Modal open on screen but absent from the accessibility tree, so no element reference for upload | Finish manually at the listing URL |
| `tooling_form_not_interactable` | Embedded form accepts neither clicks nor typed input (iframe or shadow DOM) | Finish manually at the listing URL |
| `upload_path_rejected` | File upload refused because the CV is not on a session-readable path | Connect a folder once, then reruns work |
| `wrong_cv_only_option` | The correct CV cannot be attached and only another company's CV is available | Finish manually, CV is in the pack folder |
| `missing_answer` | A required field has no answer in the answer bank | Answer once, it is banked forever |
| `ats_gate_failed` | Weighted coverage below 0.85 on a genuine, non-fabricatable gap | Decide whether to send anyway |
| `write_not_verified` | Board write did not land after a retry | Check the card, pack folder is intact |
| `source_unavailable` | A sourcing source failed its access check | Usually a login that expired |
| `run_budget_reached` | Time or context ran out with roles still queued | Nothing; the next run picks them up |

## Ledger

Append one entry per role as it finishes, **as it finishes**, not at the end. A
run that dies mid-way must still leave a usable record. Write it to the scratch
directory as `apply_run_<date>.json`.

```json
{
  "role": "Forward Deployed Engineer",
  "company": "GoldFern",
  "notion_page_id": "...",
  "jd_url": "https://...",
  "fit_score": 8.2,
  "ats_weighted_coverage": 1.0,
  "outcome": "blocked",
  "blocker_class": "tooling_modal_unreadable",
  "channel_attempted": "linkedin_easy_apply",
  "attempts": 2,
  "what_was_tried": "Easy Apply modal reached the resume step twice. Modal absent from the accessibility tree at filter=all, so no ref for the file input. Discarded cleanly.",
  "user_action": "Finish manually at the listing URL, CV is in the pack folder",
  "pack_folder": "Career/182_GoldFern_Forward_Deployed_Engineer",
  "timestamp": "2026-09-16T16:04:00Z"
}
```

`outcome` is one of `submitted`, `packed`, `blocked`, `skipped`. Every role gets
exactly one entry. A role with no entry is a bug in the run, not a quiet success.

## Board flags

Map the outcome onto `Application Flags` so the board stays readable without the
report:

| Outcome | Status | Flags |
|---|---|---|
| `submitted` | `Applied` + `Date Applied` | `Submitted` |
| `packed` | `Ready to Apply` | clear, or `Needs manual review` below the bar |
| `blocked`, hard stop | `Ready to Apply` | `External registration required` for account walls, else `Application blocked` |
| `blocked`, soft | `Ready to Apply` | `Application blocked` |
| `skipped`, closed listing | `Backlog` | `Application blocked` |
| `skipped`, deduped | `Backlog` | clear, revival condition in Notes |

Write the blocker class and the user action into `Notes` in plain words. The next
run reads those flags: `Application blocked` and `External registration required`
exclude a card from the queue until a human clears it, so a blocked role does not
burn budget on every subsequent run.

## Escalation rule

If three consecutive roles fail with the same `blocker_class`, stop attempting
that channel for the rest of the run and route remaining roles elsewhere or pack
them only. Report it once as a channel-level problem rather than as three
identical role-level failures. A systemic break deserves one clear sentence, not
a repeated line.
