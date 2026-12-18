---
name: digest
description: The Cueversa end-of-day digest. Reports which jobs were applied for today and with what evidence, checks Notion and Supabase agree, lists blockers and failed attempts, snapshots the pipeline, and, when the user has turned it on, emails them one list of good-fit roles stuck behind signup or account walls so they can clear them in one sitting. Use when the user asks "what did I apply to today", "end of day summary", "daily digest", or when the scheduled digest fires. Read-only except that one optional email to the user's own address.
---

# digest: today, in one screen

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

Mostly read-only: never change a card, a Supabase row or a Drive file, and never
apply to anything. Read `../../shared/pipeline-rules.md` and
`../../shared/supabase-layer.md`.

"Today" is the calendar day in `run.timezone`, from midnight to now.

## Steps

1. **Applied today (Notion).** Cards whose Date Applied is today, plus cards
   whose Status moved to Applied, Recruiter Call, Interview, Offer or Closed today
   (Last Touch today). For each applied card: company, role, type and contract
   terms, pay as stated, location, Fit Score, priority, CV link, JD link, card
   link, and the confirmation-evidence line from Notes.
2. **Applied today (Supabase)**, if connected, read-only:
   `report_applied_between(<start of today>, now())` and
   `report_application_attempts(<start of today>)`. Compare with Notion by
   company and role: confirmed in both; applied in Notion only; applied in
   Supabase only. Do not repair anything: list mismatches.
3. **Evidence.** A role counts as verified only when its Notes carry a
   confirmation page or email. Otherwise report "applied, evidence not recorded".
4. **Blockers and failed attempts today**, with the blocker text.
5. **Pipeline snapshot**, counts only: jobs marked Apply, Skip and Needs you
   today; CVs built today; Ready to Apply queue size; interviews and rejections recorded today; follow-ups due
   tomorrow; every card currently at Interview or Offer with its latest note.
   Do not read email here; replies are the replies skill's job.
6. **Account walls.** Cards with flag External registration required, Status
   Backlog or Ready to Apply, a Fit Score set (so genuinely evaluated), not dead,
   stale or duplicate per their Notes. Sort by Fit Score, cap 10.
   - None: say "0 account-wall roles" in the digest; send nothing.
   - Some, and `run.account_wall_email` is true and Gmail is connected: send ONE
     plain-text email from the connected account to
     `answer_bank.identity.application_email` (the user's own address, never
     anyone else), subject "Cueversa: N role(s) behind a signup wall, worth
     applying". One line per role: company, role, Fit Score, portal URL and
     provider exactly as on the card, and one clause on why it is worth the
     signup (the evidence match from Notes). Close with "Register with
     <application_email> unless a card says otherwise." No attachments. Under
     200 words.
   - Gmail unavailable or the email setting off: list the same roles and
     portal URLs in the digest itself and say why no email went.
6a. **Stranded decisions.** From the "To build" view: every card with Decision
   `Apply`, no Folder, and `Decided` more than 24 hours ago. Name each one
   ("Marked to apply but no CV yet: Staff Nurse at X, since Tuesday") and the
   likely reason (the CV builder hasn't run, ran out of time, or hit a
   problem). This is a defect, so it goes near the top.
6b. **Job alerts arriving?** For each enabled `email_alerts` channel with
   `alerts_expected_since` set and no `first_alert_seen`: if more than about 30
   hours have passed, search Gmail once (read-only) for the channel's senders.
   - Found: say "Your LinkedIn job alerts are arriving." (The digest stays
     read-only; the next sourcing run records `first_alert_seen`.)
   - Not found: one plain paragraph near the top of the digest: "Your job alerts
     haven't arrived yet." Then the likely causes, in order: Gmail is connected
     to a different address from the one LinkedIn emails (name both addresses
     if known); the alerts were set to the LinkedIn app notifications only, not
     email; LinkedIn's emails are going to another folder or tab (search there
     too before saying this); or no new matching jobs were posted. End with the
     one thing to try, and that "set up Cueversa" can fix it with them.
   - Gmail not connected at all: say alerts can't be read until Gmail is
     connected.
   Keep repeating this note daily until alerts arrive or the user turns the
   channel off.
7. **Write the digest.** Headline with today's applied count (a plain zero is a
   valid result; say why if the cards show it, such as an empty queue or
   blockers). Then the applications, blockers, mismatches, snapshot, what is
   queued for tomorrow, and the account-wall line. Under about 350 words. No em
   dashes. Estimated pay labelled estimated.
8. If an artifact or doc tool is available, save the digest as a doc titled
   "Cueversa digest <date>". Finish with the digest as the final message so a
   push notification carries it.

Unattended run: no questions. Never invent anything. If a source is
unreachable, say which and report what could be read.
