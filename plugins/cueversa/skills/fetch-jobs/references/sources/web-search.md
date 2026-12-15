# Source recipe: web search to company career pages

Runs when the `web_search` channel is enabled in `config.channels` (see
`../../../../shared/channels.md`). Every channel, LinkedIn included, is the
user's choice. It uses the
`WebSearch` and `WebFetch` tools, not a browser session, so it needs no login and
cannot hit a credential wall.

## Why it is worth a slot

Every other source shows roles a job board chose to surface. This one reaches the
company's own applicant tracking system directly, which matters for two reasons.

**Coverage.** Plenty of companies post to Greenhouse, Ashby or Lever and never
syndicate to LinkedIn, or syndicate late. Those roles are invisible to every
other source in this skill.

**Submittability.** The routing order in `../../../apply/references/submit_channels.md`
puts a company's own ATS at the top, and this source produces exactly that: a
direct Ashby, Greenhouse or Lever link. Those forms are fully reachable in the
accessibility tree, which is what makes autonomous submission work. LinkedIn Easy
Apply modals are not. A role found here is usually more applicable than the same
role found on LinkedIn.

## The problem this source brings with it

Search indexes are full of dead listings. A result's date is the date the crawler
last saw the page, not the date the role was posted. Aggregators re-host postings
that closed months ago and rank well for them. A pulled ATS listing does not
404: it quietly redirects to the company's board index and returns HTTP 200.

Observed on this board: a Wiz role scored 7.7 and both of its apply links were
dead, one a 404 and one a Greenhouse board answering "job board no longer
active". The run had already spent a score and a card on it.

**So nothing from this source is trusted until the liveness gate passes.** See
"The liveness gate" below. It is not optional and it is not a formality.

## Building the queries

For each entry in `profile.searches`, build queries in two families. Run the ATS
family first: it yields directly submittable links.

**Family 1, ATS hosts.** One query per host per search term, with the config's
location:

```
site:job-boards.greenhouse.io "<role title>" <location>
site:boards.greenhouse.io "<role title>" <location>
site:jobs.ashbyhq.com "<role title>" <location>
site:jobs.lever.co "<role title>" <location>
site:apply.workable.com "<role title>" <location>
site:careers.smartrecruiters.com "<role title>" <location>
```

**Family 2, company careers pages.** Catches companies running their own board,
with aggregators excluded at the query so they never cost a fetch:

```
"<role title>" careers <location> -site:linkedin.com -site:indeed.com -site:glassdoor.com -site:talent.com -site:ziprecruiter.com
"<role title>" "apply" (careers OR jobs) <location> -site:linkedin.com -site:indeed.com
```

Add a freshness hint where the tool supports one, but **never treat it as
proof** - it filters on index date. It narrows the result set; it does not
establish that anything is live.

Cap this source at roughly 3 queries per search term and take the first page of
each. Past that the results turn into aggregator noise and older index entries,
and the fetch budget is better spent on the liveness gate.

## What this source is for, and what it is not for

Web search **discovers roles no other source surfaced**. That is its whole job.

**It is never used to re-find a role that already has a URL.** A role sourced
from a digest, a feed or the board already carries its canonical link, and that
link is the role's identity. Searching for it again returns a posting with a
similar title, which is frequently a different req at a different location, and
scoring from that is scoring the wrong job. Open the URL you were given.

Searching for a known role's **own ATS page** is the one permitted exception,
because a direct ATS beats Easy Apply in the routing order. It is subject to the
sibling-req rule in `linkedin-email-alerts.md`: the ATS posting substitutes for
the sourced one only when the title **and** the location or market both match.

## Reading a result

Take the canonical apply URL from the result link, not from the snippet text.
Then, per result:

1. **Drop aggregators immediately.** `liveness.is_aggregator(url)` decides.
   These re-host other boards, duplicate listings already sourced elsewhere, and
   are the single largest source of stale results. They are dropped at zero cost,
   before any fetch.
2. **Drop anything already on the board** via `classify` in `../../scripts/dedupe_key.py`,
   per `../dedupe.md`, before spending a fetch on it. Web search surfaces the same
   role repeatedly across query families, so dedupe runs here, not only at Phase 3.
3. **Fetch the page** with `WebFetch`. Keep the final URL and the HTTP status,
   because the redirect is the signal.
4. **Run the liveness gate** below.
5. Only then normalise, score and card it like any other listing.

## The liveness gate

`scripts/liveness.py` decides, from the fetched page. Never from a snippet, never
from a search result date, never from the URL looking plausible.

```python
from liveness import check
verdict = check(url, html, final_url=final_url, status=status,
                max_age_days=run.get("max_posting_age_days", 30))
```

Four verdicts, and each one has exactly one correct response:

| Verdict | Meaning | Response |
|---|---|---|
| `live` | Recent posted date, or an open apply path, and no closed marker | Proceed: normalise, score, card |
| `stale` | Genuine listing, posted older than the window | Card it as `Backlog`, flag `Stale posting` with the age in Notes. **Never auto-submit.** An old posting is often filled but not taken down |
| `dead` | 404, board-index redirect, closed phrase, expired `validThrough`, or an aggregator | No card, no score. Tally it as "dropped, not live" in the report |
| `unknown` | No closed marker, no posted date, no apply affordance | Card it as `Backlog`, flag `Liveness unverified`. **Never auto-submit.** Silence is not proof of life |

`dead` is the only verdict that discards a role. `stale` and `unknown` keep the
role visible for a human decision, because the cost of hiding a real role is
higher than the cost of a flagged card. `unknown` is deliberately not treated as
live: a page this script cannot read is a page the run cannot vouch for.

A server error returns `unknown`, never `dead`. A role is not discarded over a
transient blip.

## Re-verify before submitting

Sourcing and submission can be hours apart, and a scheduled run may pack in the
morning and submit later. **Run the gate again immediately before the first form
interaction**, on the freshly loaded page. Anything other than `live` at that
moment stops the submission and records `listing_closed` per
`../../../apply/references/blockers.md`.

This is cheap: the page is already loaded to fill the form.

## Workday

`myworkdayjobs.com` results are carded normally but never queued for autonomous
submission: Workday requires an account, which is a permanent hard stop. Flag the
card `External registration required` so the user can decide.

## Politeness

Sequential fetches, no parallel bursts against one host, and stop this source for
the run if a host starts refusing. Everything here is a public page read once.
Never fetch a page this run has already fetched.

## Reporting

Report per source: queries run, results seen, and the liveness split - how many
were `live`, `stale`, `unknown`, and how many were dropped as `dead`, with
aggregator drops counted separately. That split is the fastest way to tell
whether the query templates have gone stale and need rewriting.
