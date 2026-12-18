---
name: autopilot
description: Run the whole Cueversa loop end to end, or install it as recurring scheduled tasks. In a run, it chains the other skills in order (fetch-jobs to source, gate, pack and promote; apply to submit the Ready to Apply queue; replies to sweep the inbox; digest to summarise) and ends with one combined report. With "schedule", it installs or updates the split set of Cueversa scheduled tasks (sourcing, LinkedIn, contracts, apply, replies, digest, weekly review) based on which apps are connected. Use when the user says "run the loop", "source and apply", "go autonomous", "run my daily job search", "set up the schedule", "automate my job search", or "change my schedule". Never creates accounts, handles passwords, solves CAPTCHAs or invents answers.
---

# autopilot: the whole loop, or the schedule that runs it

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

Two modes. Read `../../shared/pipeline-rules.md` and `../../shared/connectors.md`.

## Mode 1: run the loop now

One pass, each stage with its own budget, each ending in a named state. Never
let one stage eat another's time: if sourcing runs long, cut it, do not skip
applying.

1. **Preflight**: config from Drive; connectors checked; missing apps named.
2. **Source**: `cueversa:fetch-jobs` (backlog arrears, then the ATS registry,
   then the other configured sources), with a reduced budget (about half the
   usual JD reads) so later stages have time.
3. **Apply**: `cueversa:apply` on the Ready to Apply queue, including anything
   just promoted. Needs Chrome; without it, prepare and stop at Form Ready.
   Submits only if `apply.auto_submit` is true or the user says so now.
4. **Replies**: `cueversa:replies` (needs Gmail or Chrome).
5. **Report**, combined, in this order:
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
