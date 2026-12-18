---
name: review-alerts
description: Review job-alert emails (LinkedIn job alerts and any other board's alerts) and decide, job by job, whether each is worth applying to. Reads every alert email since the last review, opens each job's full description, checks for repeats and deal-breakers, scores the match, and marks each job on the board Apply, Skip or Needs you with a one-line reason. Builds no CVs and applies to nothing; the CV builder routine picks up the Apply jobs. Use when the user asks to check or go through their job alerts, or when the scheduled alerts review fires.
---

# review-alerts: read the alerts, decide on every job

Everything the user reads follows `../../shared/talking-to-the-user.md`.

This is `cueversa:fetch-jobs` limited to the user's **email_alerts** channels,
in decide-only mode. Follow `../fetch-jobs/SKILL.md` for everything, with these
settings:

- **Channels:** only enabled channels of kind `email_alerts`
  (`linkedin_alerts_email`, `board_email_alerts`, `agencies`). Recipes:
  `../fetch-jobs/references/sources/linkedin-email-alerts.md` and
  `../fetch-jobs/references/sources/email-alerts.md`.
- **Window:** every alert email since this routine's last successful run (from
  the channel's `last_success`), so none are missed between runs.
- **Every job in every email.** One alert email often lists several jobs: each is
  its own lead.
- **Per job:** the fetch-jobs per-role order up to and including step 7
  (Decide): full job description from the employer's page where possible,
  liveness, duplicate check, deal-breakers, score, card, then Decision `Apply`,
  `Skip` or `Needs you` with the one-line reason and `Decided` set to today.
- **No CVs, no applications.** Never pack here, even if
  `run.decide_and_build_same_run` is true: this routine exists to stay short.
- **Budget:** decisions over depth. If there are more jobs than one run can
  read properly, decide on the freshest first and say how many are left for
  the next run. Never mark a job without reading its description.
- **Arrival check:** record `first_alert_seen` the first time an alert email is
  found; if the channel expects alerts and none arrived, say so plainly at the
  top of the report.

## Report

First line: "I went through N alert emails: X jobs worth applying to, Y skipped,
Z need you." Then the Apply jobs (title, company, one line on why), the Needs you
items with exactly what is needed, and "the CV builder will prepare the Apply
jobs next". Skip reasons as a count by reason. Details (per-channel counts,
already-known roles, run id) at the end.
