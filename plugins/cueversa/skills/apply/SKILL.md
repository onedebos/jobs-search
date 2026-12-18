---
name: apply
description: The Cueversa browser worker. Takes cards from the Ready to Apply queue one at a time and submits them through guest ATS forms or direct email using Claude in Chrome, uploading the tailored CV first, filling only from the answer bank, re-reading the form, submitting only when every gate passes and auto-submit is authorised, and recording real confirmation evidence. Claims each role in Supabase so two runs never apply twice. Use when the user wants applications sent ("apply to my ready cards", "work the queue", "submit the top three"), or when the scheduled apply task fires. Never sources roles, never creates accounts, never solves CAPTCHAs, never guesses an answer.
---

# apply: work the Ready to Apply queue

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

**The only output is submitted applications with real confirmation.** Planning,
pre-checking several cards and long reports are how this worker fails. Read
`../../shared/pipeline-rules.md`, `../../shared/supabase-layer.md` ("Applying"),
`references/submit_channels.md` and `references/blockers.md`.

## Scope

Execute from the queue. Never source, broad-search, choose different
opportunities, or re-score. A card that looks miscarded is worked as-is or
flagged `[SCORE AMBIGUITY]` and skipped.

## Run discipline

1. **One card at a time, all the way to a final state, before the next.** Claim a
   card only when about to open its form.
2. **At most `apply.max_cards_per_run` cards (default 3).** Stop earlier if less
   than a third of the budget remains. Never start a card you cannot finish.
3. **Skip slow cards fast.** A decision you cannot make in two tool calls (an
   ambiguous duplicate, a non-canonical card, an unreadable form) gets its flag
   and one line, and you move on.
4. **Cheapest submittable first** within the queue order: pack has a PDF in
   Drive, listing live, guest Greenhouse, Lever, Ashby, Workable,
   SmartRecruiters or Teamtailor form.
5. **A missing PDF is a two-minute fix**, not a blocker: render it
   (`../apply-pack/scripts/render_cv.py`, `--core-fonts` if the upload fails),
   upload it, continue.
6. Report last, under 200 words.

## Preflight

1. Config and answer bank from Drive (pipeline-rules section 1). Never trust a
   local cache as the source of truth. If the answer bank is missing its
   essentials (name, application email, phone, right to work), stop before any
   form and tell the user plainly: "Before I can fill in applications, I need a
   few details like your phone number and right to work. Say 'set up Cueversa'
   and pick 'Get applications ready to send'."
2. **Browser**, in `runtime.browser_order` (default: cloud browser, then Claude
   in Chrome):
   - **Cloud browser** (Claude Duet's own browser, or any remote browser this
     run has): preferred in Duet, since it needs nothing on the user's computer.
     Guest forms need no sign-in, which suits it. On the first form of a run,
     check it can attach a file; if it cannot, use Chrome for upload steps if
     reachable, otherwise record `[EXECUTION CAPABILITY GAP] file upload` and
     move on. See `../../shared/claude-duet.md`.
   - **Claude in Chrome** (`mcp__claude-in-chrome__*`, load with ToolSearch in
     one call including `file_upload` and `form_input`; read the chrome-browser
     skill if listed).
   - Neither in this run:
     - **Interactive run** (the user asked to apply): tell them plainly, "To fill
       in and send applications I need either Claude Duet or the Claude extension
       for Chrome. You don't seem to have either connected right now." If
       `runtime.mode` is `duet`, suggest running this from Duet. Otherwise offer
       the extension install from setup Phase 0c ("Want me to walk you through it?
       It takes about a minute"), and if Chrome was set up before, ask them to open
       Chrome and check the extension is signed in.
     - **Scheduled run**: report in one plain line, "Applications are ready but
       not sent: Chrome wasn't open (or the Claude extension isn't installed)."
       Say this is normal, not a failure, and do nothing else.
3. **Auto-submit**: `apply.auto_submit` true means the user authorised the final
   click when every gate passes. In Duet, Duet may still ask the user to approve
   each submission: that approval is the final click, so wait for it rather than
   treating the pause as a blocker, and if the run ends first, leave the card at
   Form Ready. False: prepare forms and stop at Form Ready.
   In an interactive run, the user saying "submit it" for a named card counts.
4. Supabase: `run_id = 'apply-<UTC>'`, `log_run_start(..., 'application')`.

## Queue order (deterministic)

From the Ready to Apply view:

1. Drop: fails the location gate, already past Ready to Apply, flagged
   External registration required or Needs manual review.
2. Fit Score descending.
3. Freshness, newest first.
4. Friction ascending: guest ATS, no login, no mandatory cover letter, no
   required personal free text, under about 100 applicants, direct employer.
5. Tie-break on the card's page id, ascending, so re-runs agree.

Zero Ready to Apply cards is the healthy state.

## Per card: 17 steps, in order

1. Load the card: Status, Fit Score, Folder, CV Variant, JD URL, Notes.
   Supabase `resolve_role_by_notion_page`; apply the canonical-card gate and the
   Notion-authoritative backlog repair (supabase-layer "Applying").
2. **Re-run the duplicate check** against live state, by requisition (same JD
   URL or requisition id), across every status. A match at Applied or beyond is
   a hard stop. Different requisitions at one employer are not duplicates.
3. **Confirm the listing is live** on a freshly loaded page, and re-check the
   location gate. Dead: check for a repost, then Status Closed with the reason.
4. **Claim**: `claim_application_by_notion_page`. Anything but `claimed` is a
   hard stop for this card.
5. **Load the pack**. No pack: build it now with apply-pack rules; cv_quality
   must PASS or the card goes to Needs manual review with the blocker.
6. **Confirm the right CV**: this role's, not a neighbour's.
7. **Open the application** in Chrome. Stage the PDF in this session's working
   directory first: that is the only path the upload tool reads. A connected
   folder or the outputs folder is rejected.
8. **Upload the CV first**, before any other field. Wait for the form to parse
   and re-render (Greenhouse especially: upload, wait, then fill).
9. **Fill** from the answer bank and the card. Type real keystrokes into text
   fields; click real labels for radios.
10. **Re-read the DOM** and check each field's required flag in the DOM, not the
    asterisk. For every combobox, select or autocomplete (phone country code,
    location, styled dropdowns), click to open it and click the option text;
    setting the text value shows the right words while the form still rejects
    it as empty.
11. **Unanswered question** that no authorised source answers (legal
    declarations, clearance, criminal record, right to work detail, salary
    history, demographics beyond policy, any personal fact): do not guess. Flag
    Needs manual review, Notes `[UNANSWERED QUESTION] <question verbatim>`, add it
    to `answer_bank.unanswered`, leave at Ready to Apply, release the claim.
12. **Validate free text** (cover letter, why this company) against
    pipeline-rules section 7. A required personal-life question is a hard stop.
13. **Validate against the card**: title, company and attached file match.
14. **Gate check.** Submit only if ALL hold: canonical card, still Ready to
    Apply, no duplicate, URL matches the card, role live, right CV uploaded,
    every field filled and re-read, no unanswered question, no unresolved
    declaration, no account wall, no unrelated Needs manual review. Log the
    attempt (`log_application_attempt`) whichever way it goes.
15. **Submit** only when the gate passes and auto-submit is authorised. Never
    click submit again as a retry hoping for a different result. Not authorised,
    or the environment cannot perform the final click: flag `Form Ready` with
    company, role, URL, reason and time in Notes, release the claim.
16. **Verify success**: a confirmation page, an explicit message, or a
    confirmation email in the application inbox. No confirmation seen means it
    did not go: record what was and was not seen, leave Ready to Apply, release,
    and never blindly retry (some ATSs cap re-applications).
17. **Only then** set Applied, Date Applied, flag Submitted, and the confirmation
    evidence and time in Notes; verify the write; `complete_application(...,
    'applied')`. Submission confirmed but a write failed: never re-submit; see
    supabase-layer "Applying" step 6.

Any exit between steps 4 and 17 that is not a confirmed submission calls
`release_application`.

## Account walls: one check, then leave

Stop on sight, zero attempts. Do not hunt for a guest route. Flag External
registration required, one line: portal URL, provider, "register with
<application_email>". The end-of-day digest emails these to the user.

## Flags and states

See `references/blockers.md`. In short: Form Ready (prepared, final click is the
only step left); Needs manual review with `[UNANSWERED QUESTION]` or
`[SCORE AMBIGUITY]`; Application blocked only for a reproduced employer-side
fault (move to Backlog when it recurs across runs);
`[EXECUTION CAPABILITY GAP]` in Notes when this run's browser lacks something
the card needs (for example file upload), left at Ready to Apply and retried
later. Two attempts per step, then classify and move on.

## LinkedIn self-applications (only if budget clearly remains)

Users also apply by hand, invisible to the board. If time remains after the
cards: open LinkedIn's saved jobs, click the Applied filter chip, read the first
two pages, and for each entry with no card: `resolve_existing_role`; found means
attach with `register_notion_card(..., allow_additional => true)`; not found
means reserve, create a card at Applied flagged Needs manual review ("reconstructed
from LinkedIn tracker"), confirm. Never guess a Fit Score or a JD URL. Never
mark Applied on a fuzzy match. Skip this section entirely when short of budget.

## Report (under 200 words, last)

Lead with submissions and the evidence seen. Then one line each: Form Ready,
Needs manual review with the exact tagged text, Application blocked and on
what, execution gaps, account walls with portal URLs, and whether every pack
touched has its PDF in Drive. `log_run_finish`. Telemetry row if enabled.
