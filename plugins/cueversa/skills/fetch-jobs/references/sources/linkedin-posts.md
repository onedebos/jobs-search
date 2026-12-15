# Source recipe: LinkedIn posts (network feed)

Runs when the `linkedin_posts` channel is enabled in `config.channels` (see
`../../../../shared/channels.md`). Every channel, LinkedIn included, is the
user's choice. It rides the user's own logged-in
LinkedIn session via the browser tools, same account and access check as the
`linkedin` job-board source - no separate login needed if that check already
ran earlier in the same pass.

Organic posts surface roles a keyword job-search never will: a founder
posting "we're hiring," a recruiter sharing a role before it's indexed as a
listing, or - the highest-value case - a 1st-degree connection announcing
their own team is hiring.

## Access check (preflight)

Same as `linkedin.md`: open `https://www.linkedin.com/feed/` and confirm a
logged-in state (feed with the user's avatar, not a sign-in wall). If logged
out, skip this source and report it the same way `linkedin.md` does. Never
enter credentials.

## Running a search

There's no query string for "posts about hiring" - this is a scroll-and-scan
pass over the feed, bounded by `run.max_post_searches_per_run` (default 3)
scroll-pages so a single run doesn't turn into an unbounded feed crawl:

1. Navigate to `https://www.linkedin.com/feed/`.
2. Read the visible posts with `get_page_text` or `read_page`.
3. Scroll down one page, pause briefly, read again.
4. Repeat up to the configured cap.

Also check the Notifications tab (`linkedin.com/notifications/`) and the
Jobs tab's "Recommended for you" surface for LinkedIn's own algorithmic job
suggestions - these are a related but distinct signal from organic posts
(LinkedIn surfacing a listing it thinks fits, rather than a person posting
about a role) and are worth a quick pass in the same run since they're free
once the feed pass is already underway.

## Reading a listing

For each post that mentions an open role (phrases like "we're hiring",
"join our team", "open role", a shared job listing, or a repost of a job
card):

- **Company** - the poster's own company/page if they're posting about their
  own team, or whoever the post names.
- **Role title** - from the post text or an attached job card.
- **Job URL** - a native LinkedIn job link, an external ATS link, or an
  "Apply" button attached to the post. If the post has no link at all (a bare
  "DM me if interested"), it can't be scored or carded without a JD to read -
  surface it in the run report as a manual-follow-up lead instead of silently
  dropping it, naming the poster and a one-line summary.

Where a URL exists, treat it exactly like any other harvested listing:
normalise, fetch the JD (guest API for LinkedIn job links, direct fetch for an
ATS host), and hand it into Phase 3 for dedupe and scoring like any other
source.

## Warm-network signals

A hiring post from a **1st-degree connection about their own team** is the
strongest signal this skill can capture - stronger than a "meet the hiring
team" panel match, since it's a direct, currently-active personal connection.
Set `referral_available: true` for these. A post merely shared/reposted by a
connection (not about their own team) is a much weaker signal - leave network
flags unset unless the original poster is also a 1st/2nd-degree connection.

## Politeness and safety

- Read-only: never like, comment, share, repost, follow, or message from this
  source. Scrolling and reading are fine; don't click into individual
  profiles beyond what's needed to see who posted and their company.
- Same pacing discipline as `linkedin.md` - pause between scrolls, stop
  immediately on a security checkpoint or CAPTCHA and flag "Needs manual
  review" rather than working around it.
