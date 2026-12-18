---
name: weekly-review
description: The Cueversa weekly review. Computes the week's numbers (applications out, replies in, review-SLA breaches, throughput per source), conversion by fit band, reachability and lane, judges whether the rules are working, synthesises recurring interview gaps into proposals, audits CV packs against the writing standard, reconciles Notion with Supabase (sync cursor, conflicts, stale claims, drift), lists every account-wall role for one sitting, and flags anything rotting. Use when the user asks "how is my job search going", "weekly review", "what's working", or when the scheduled weekly review fires. Reports and proposes; never edits config, gates, the evidence bank or the CV standard.
---

# weekly-review: numbers, not impressions

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

This is the feedback loop that decides whether the rules work. Compute, do not
estimate. Read `../../shared/pipeline-rules.md`, `../../shared/supabase-layer.md`
and `../fetch-jobs/references/notion-board.md` (measurement traps).

Read the board through saved views. Supabase calls are `cueversa_api.report_*`
plus the sync functions, `run_type 'review'`.

## 1. Throughput (past 7 days)

Applications submitted per day; JDs read per day (from the run log); cards
created; unread job-alert emails (count only, Gmail search, nothing opened for
state change); Backlog cards with an empty Fit Score split into under and over
24 hours old.

**Headline: the 24-hour review SLA.** Every card should have its JD read and a
Fit Score written within 24 hours of creation. Count breaches, separating
correctly gated cards (flagged Application blocked with a quoted gate: finished
work) from genuine arrears. Read page bodies before calling a card unexamined:
an empty Fit Score does not prove the JD was never read.

Use `report_run_log` and `report_scan_results` for per-task and per-source
numbers. Say plainly whether the current schedule keeps up.

**Decide-to-build lag**: for cards marked Apply this week, the median and worst
hours from `Decided` to a built CV, and any still stranded. A growing lag means
the CV builder needs more runs or a bigger `run.packs_per_run`.

## 2. Conversion

For every card at Applied, Recruiter Call, Interview, Offer or Closed: the share
reaching a recruiter reply or later, by Fit band (8.0+, 7.0 to 7.9, 6.0 to 6.9,
5.0 to 5.9, unscored), by reachability signal (under 100 applicants, posted
under 5 days, direct employer vs agency, warm connection), and by Role Category.
Report how many applied cards carry a category you trust; do not draw lane
conclusions from a thin or dirty sample. State that self-applications outside
the board are not counted unless reconciled.

## 3. Judge the rules

Say explicitly whether evidence plus reachability is outperforming score, or
whether there is not enough data. Never recommend reinstating a score threshold
or a promotion cap. If reachability is not predicting replies either, say so.
Also judge, each with a number: second and third applications at one employer
(and whether any got replies); contract roles sourced, applied, day rates
against the floor; roles a years-of-experience bar would once have blocked and
whether any converted; **per-channel yield** (seen, carded, promoted, applied,
replies) from `report_scan_results` and the channels' `last_success` /
`last_failure`, naming channels that keep returning zero or failing and
suggesting either fixing the saved search, switching that board to its email
alerts, or disabling it. Never change channels; propose.

## 4. Interview gap synthesis (propose, never apply)

Read the page bodies of cards at Recruiter Call or beyond for debriefs and
structured gaps recorded by `cueversa:provide-update`. Group gaps by theme across
all such cards. Report only themes recurring in two or more interviews, naming
each occurrence (company, role, what was asked). Cross-check each against the
evidence bank, skill screeners and credentials: a gap where the bank claims strength is
a mismatch to flag; a gap in an area already gated is the gate working. One
sentence per theme proposing a change for the user to approve. Zero recurring
themes is a valid finding.

## 5. CV pack audit

For packs built this week: how many carry a cv_quality PASS and their supported
coverage; any LOW FIT, blocker or promotion without PASS (a defect); any
rewritten bullet whose numbers or technologies do not trace to the bank; any
unmapped bullet; any lane-only bullet or `not_held`/`unverified` skill on a CV;
lane usage counts. Rewritten bullets are allowed: do not flag one merely for not
being verbatim. Report only; never edit the standard, lanes, bank or scorer.

## 6. Supabase reconciliation (if connected)

1. **Incremental Notion sync** (this review is the only place the cursor moves):
   `get_sync_cursor('job_pipeline_notion_incremental')`; page the Sync view
   newest-first in view mode, 100 rows a page; derive `page_id` from each URL;
   keep only rows strictly newer than the cursor tuple (Last Edited, page_id);
   stop when a whole page is at or before the cursor; send each page's rows to
   `sync_notion_cards_batch`. If every page had zero errors and zero unmapped,
   `advance_sync_cursor` to the newest processed tuple; otherwise do not advance,
   record a `notion_incremental_sync_errors` checkpoint and report the counts.
   Identified and backlog are the same state, never drift.
2. `report_conflicts(true)` grouped by type, naming the oldest that need a human.
   A growing `search_url_not_jd` count is sourcing noise, not a dedupe defect.
3. `report_stale_reservations_and_claims()`: a few self-heal; anything stuck
   for days means a worker is failing before it confirms.
4. `report_roles_without_cards()`, `report_roles_with_multiple_cards()`.
5. `report_status_drift()`: unconfirmed cards and real status mismatches.
6. `report_reconciliation_checkpoints(now() - interval '7 days')`: failed
   incidents logged by other tasks.
7. `report_application_attempts(now() - interval '7 days')`: outcome counts.
8. `report_ats_boards()` and the registry: boards not scanned in days or failing.

## 7. Blockers that repeat

One consolidated list of every role behind an account wall (portal URL,
provider), so the user can register for them in one sitting, plus roles waiting
on a human send (for example a direct email to a named person).

## 8. Housekeeping

Cards near `run.max_posting_age_days` still unread; Ready to Apply cards blocked
over a week; warm paths noted but never used; Drive files that look like stray
duplicates or placeholders of the config, answer bank or registry (report, never
delete); superseded registry files piling up.

## 9. Schedule health

`list_triggers`: any Cueversa scheduled task whose last run failed, was
suspended (for example the user's computer was offline) or has not fired when
expected. If the user set a timezone with daylight saving and a task stores UTC
cron, flag drift near a changeover and propose the corrected cron; change a task
only if the user has asked this review to keep schedules in step.

## Report

Lead with three numbers: applications out this week, replies in, SLA breaches.
Then short sections for each part above. Then at most three recommendations,
each tied to a number computed here. Short enough to read on a phone. Save as a
doc titled "Cueversa weekly review <date>" if a doc tool is available.
