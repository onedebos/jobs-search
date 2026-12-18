# Source recipe: LinkedIn job-alert emails (Gmail)

Runs when the `linkedin_alerts_email` channel is enabled in `config.channels` (see
`../../../../shared/channels.md`). Every channel, LinkedIn included, is the
user's choice. It reads the alerts inbox through the Gmail connector, or
the logged-in Gmail in Chrome when the connector is on another account; read-only,
same as every other source.

The inbox is the user's **alerts inbox**: `answer_bank.identity.alerts_email`,
or `application_email` when no separate alerts address is set. Many users have
two or three Gmail accounts; job-alert digests land in one specific one. Never
confuse them.

## Alerts that never arrive

When the first alert email is found, write `first_alert_seen` (UTC date) on the
`linkedin_alerts_email` channel. When the channel has `alerts_expected_since`
and the search finds nothing at all from LinkedIn's alert senders, say so in the
report's first lines in plain words, not just as a zero (the digest follows up).

## Access check (preflight)

**Prefer the Gmail connector** when it is signed in as the alerts address:
search `from:jobalerts-noreply@linkedin.com newer_than:2d` (and other alert
senders) and read threads. Read-only.

**Otherwise, Chrome by identity, never by URL index.** Open

```
https://mail.google.com/mail/u/?authuser=<alerts address>
```

Google resolves `authuser` to the matching signed-in account whatever its
position. Read the account indicator (avatar or page header) and confirm it
shows the alerts address before reading anything.

**Never use `/mail/u/0/`.** `u/N` is a position in whichever accounts are signed
into that browser profile, not an identity: a run that opens index 0 can land on
the wrong mailbox and wrongly report the right one as unreachable.

If neither route reaches the alerts inbox, do **not** click through an account
chooser or sign-in screen. Report "LinkedIn email alerts: alerts inbox not
reachable" and move on. Navigating directly to an account's own URL is ordinary
navigation; interacting with an authentication surface is not.

## Running a search

**Scope: the rolling 24 hours back from this run's start time.** Only digests
inside that window are opened. This is not a preference, it is the window the
whole sweep is scoped to.

Gmail's `newer_than:` is coarse and calendar-flavoured, so it cannot express a
rolling window on its own. Query slightly wide, then filter precisely:

```
from:jobalerts-noreply@linkedin.com newer_than:2d
```

Then **read each result row's own timestamp and compare it to the cutoff**
(run start minus 24 hours). Open only the rows inside it. A digest older than the
cutoff is not opened, not extracted and not scored, however good its subject
looks.

Querying wide without then filtering is the failure this rule exists to stop: it
silently widens the sweep to two days, and the run only stays in scope by luck of
which rows it happened to open first. Observed 2026-09-18.

State the split in the report: how many digests matched, how many were inside the
24-hour cutoff, and how many of those were opened. This surfaces
LinkedIn's own "Job alert" digest emails - each digest bundles one or more
recommended roles matching the user's saved search criteria on LinkedIn.

## Reading a listing

Each digest email contains one or more job cards, each with a clickable job
title. For each email in the search results:

1. Open the email.
2. Use `find` on a job-title link to get its `ref`.
3. Call `read_page` with that `ref_id` and `filter:"all"` to extract the raw
   `href` - this returns the destination URL **without clicking through**, so
   it doesn't load the destination page or spend an extra navigation.
4. The href contains the job id as `/jobs/view/<id>/...` or, for the redirect
   variant, `/comm/jobs/view/<id>/...` - both carry the same numeric id.
   Normalise to `https://www.linkedin.com/jobs/view/<id>/` for dedupe, exactly
   like the `linkedin` source.

Do not rely on the email's own snippet text for the JD - it's a truncated
teaser.

### Open the JD from the link the alert gave you

**The href in the digest is the role's identity. Open that URL. Never search for
the role again.**

Try the guest endpoint first, but expect it to fail from a cloud session
(ROBOTS_DISALLOWED), in which case **navigate the browser to the canonical
`https://www.linkedin.com/jobs/view/<id>/` URL you already extracted** and read
the JD from the rendered page. LinkedIn lazy-loads the description, so scroll the
job pane once before reading; if the body still is not in the accessibility tree
after two attempts, record `tooling_jd_unreadable` and move on.

Never re-derive a role's URL with a web search. A search returns *a* posting with
a similar title, not *this* posting, and the two are routinely different reqs. See
"Never substitute a sibling req" below, which exists because a run did exactly
this and scored the wrong posting.

### Never substitute a sibling req

Large employers post the same role separately per market, and the postings differ
in location, level and sometimes comp while sharing a title word for word.

Looking up a role's own ATS page is encouraged, because a direct ATS beats
LinkedIn Easy Apply in the routing order. But an ATS posting may only stand in
for the sourced one when **both the title and the location or market match**. If
the ATS page says San Francisco and the sourced role says London, it is a
different req: do not read it in place of the real one, do not score from it, and
never submit to it.

When the sourced role's own JD cannot be read and only a sibling can, the sibling
may inform a note, never a score and never a submission. Mark the card
`JD unread` and leave it out of the submit queue. Observed 2026-09-18: a run read
an Aircall NA West req in place of the sourced UKI role and reported its score as
the UKI role's. The texts happened to be identical, so the number survived by
luck. The method did not.

## Warm-network signals

LinkedIn alert emails don't carry connection-tier info the way the live
job-search UI or a JD's "Meet the hiring team" panel do. Leave
`referral_available` / `recruiter_warm` unset from the email itself; if the
guest-API fetch or a follow-up browser visit to the JD shows a hiring-team
panel with a 1st/2nd-degree contact, set it from that, same as any other
source.

## Politeness and safety

- Read-only on Gmail: never archive, delete, mark read/unread, label, or
  reply to anything from this source.
- Never send anything from the alerts inbox or any other account reached
  through this browser.
- One tab, sequential actions - same pacing discipline as every other source.
- If a security checkpoint or unusual Google prompt appears, stop the source,
  flag "Needs manual review", and move on rather than trying to click through
  it.
