---
name: autopilot
description: Run the whole Cueversa loop end to end, or install it as recurring routines. In a run, it chains the skills in order (review-alerts and fetch-jobs decide Apply, Skip or Needs you on each job; apply-pack builds CVs for the Apply ones; apply submits; replies sweeps the inbox) and ends with one combined report. With "schedule", it installs or updates separate single-purpose routines (standard or focused set: find jobs, review alerts, build CVs, apply, replies, daily summary, weekly review), or gives a Claude Duet routine to paste. Use for "run the loop", "go autonomous", "set up the schedule", "change my schedule".
---

# autopilot: the whole loop, or the schedule that runs it

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

Two modes. Read `../../shared/pipeline-rules.md` and `../../shared/connectors.md`.

## Mode 1: run the loop now

One pass, each stage with its own budget, each ending in a named state. Never
let one stage eat another's time: if sourcing runs long, cut it, do not skip
applying.

1. **Preflight**: config from Drive; connectors checked; missing apps named.
2. **Decide**: `cueversa:review-alerts` if there are alert channels, then
   `cueversa:fetch-jobs` on the other channels (backlog arrears first), with a
   reduced budget (about half the usual job description reads) so later stages
   have time. Every job gets Apply, Skip or Needs you.
3. **Build**: `cueversa:apply-pack` in build mode on the jobs marked Apply that
   have no CV yet.
4. **Apply**: `cueversa:apply` on the Ready to Apply queue, including anything
   just promoted. Needs Chrome; without it, prepare and stop at Form Ready.
   Submits only if `apply.auto_submit` is true or the user says so now.
5. **Replies**: `cueversa:replies` (needs Gmail or Chrome).
6. **Report**, combined, in this order:
   1. Submitted, with confirmation evidence.
   2. Promoted and waiting, with why each did not go (not authorised, blocker,
      out of budget).
   3. Blocked, grouped by class, each with the single action the user can take.
   4. Replies that moved cards; anything time-sensitive first.
   5. Answers still needed: unanswered form questions, verbatim.
   6. What did not get done and why. A run that quietly drops work is worse
      than one that admits it.

Each stage obeys its own skill's rules exactly; autopilot adds no shortcuts.

## Mode 2: "schedule"

If `runtime.mode` is `duet`, or the user says they have Claude Duet, do not
create scheduled tasks: follow `../../shared/claude-duet.md` and give them the
filled-in routine to paste into Duet. The steps below are for everyone else.

Install or update the recurring tasks in `references/scheduling.md`.

1. Check connectors (silently) and read the config.
2. List existing scheduled tasks; Cueversa tasks are named "Cueversa: ...".
   Update those in place; never create duplicates.
3. Propose the set that fits what is connected, with times in the user's
   timezone, in one short list. Ask once for changes (times, how many apply runs,
   which channel groups to run, and how often for their field).
4. Create or update each task with a standalone prompt per
   `references/scheduling.md`, marking browser tasks as needing the user's
   computer, with push notifications on.
5. Confirm in a few lines: each task, when it runs, which approval setting it
   got, and the one-time actions for the user (keep Chrome open; turn on
   automatic approval in each task's settings if they want fully unattended
   runs).

Never pause or delete a task unless the user asks.

## Guardrails

Never creates an account, enters a password or solves a CAPTCHA. Never invents a
skill, year or answer. Never submits a wrong CV. Never sends email beyond what
pipeline-rules section 12 allows. Never asks questions in a scheduled run.
