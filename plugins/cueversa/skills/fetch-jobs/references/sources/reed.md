# Source recipe: Reed (reed.co.uk)

Reed has no public API available to this session; harvesting rides the user's
own logged-in browser session via the browser tools, same as LinkedIn. The
user has a registered Reed account (signed in via Google). Read-only and
polite, same as every other source - this is the user's real account.

## Access check (preflight)

Open `https://www.reed.co.uk/jobs` in a browser tab. Logged in shows the
user's name in the top-right nav instead of a sign-in link.
If logged out: skip this source, report "Reed: user not logged in - log in at
reed.co.uk and re-run". Never enter credentials - Reed sign-in is Google
OAuth for this user, so a login wall means stopping, not attempting to
authenticate.

## Running a search

URL pattern (one navigation per query in `profile.searches`):

```
https://www.reed.co.uk/jobs/<keywords-slug>-jobs-in-<location-slug>?q=<url-encoded keywords>&dateCreatedOffSet=<offset>
```

- `dateCreatedOffSet` values: `anytime`, `today`, `lastthreedays`, `lastweek`,
  `lasttwoweeks`. Use `lastweek` to match the config's default
  `posted_within_days: 7` (pick `lastthreedays` or `today` if the config sets
  a shorter window).
- Reed's own slug in the URL path doesn't have to be exact - the `q=` query
  param is what actually drives the search, so keyword and location can be
  typed into the search box and submitted rather than hand-built if easier.
- Reed lists both **Permanent and Contract** roles in the same search (a
  `Job type` filter in the left sidebar can narrow to Contract) - the user is
  `contract_friendly`, so do not filter contract roles out; read `type` off
  each card (Permanent / Contract / Temporary) and pass it through as-is so
  the scorer's day-rate-vs-comp-floor logic (see the scorer docstring) applies
  correctly to contract listings.

## Reading the results list

Each result card shows: title, poster ("N days/weeks ago by <company>"),
salary or day rate (or "Competitive salary" when not disclosed), job type
(Permanent/Contract/Temporary, full-time/part-time), location, and
remote/hybrid/on-site. A "Featured" or "Easy Apply" tag may appear - "Easy
Apply" is Reed's own quick-apply, not a signal to act on here (this skill is
read-only). Some cards show a "You may need visa sponsorship" notice inline -
worth carrying into `jd_must_haves`/flags context but never a reason to skip a
role, since the candidate's UK right-to-work note in the config already covers
the honest answer to that question.

`get_page_text` on the search-results page tends to grab only one card's text
rather than the whole list (a quirk of how Reed structures the DOM) - if a
full-list read is needed, `read_page` (filter interactive, or a modest depth)
or a scroll-and-repeat-screenshot pass works more reliably than relying on one
`get_page_text` call over the whole results page.

## Reading a single job URL (single-URL mode)

A direct link looks like `https://www.reed.co.uk/jobs/<slug>/<jobId>` (the
numeric `jobId` at the end is Reed's own reference number - shown again at the
bottom of the page as "Reference: <jobId>" - use `host+jobId` as the dedupe
key). Clicking a card in search results opens an in-page modal preview first;
its top-right icon ("Open in new tab") gives the canonical detail-page URL.
Navigate straight to the canonical URL for a clean read.

## Reading a JD

Navigate to the canonical `reed.co.uk/jobs/<slug>/<jobId>` URL, then call
`get_page_text` directly - **no scroll-and-expand dance needed** (unlike
LinkedIn, Reed's detail page renders the full "Full job description" body on
load). Extract:

- **must-have skills** - from "About You" / "Technical Experience" /
  "Essential Requirements" style sections. Reed postings vary widely in
  structure (agency-written vs employer-written) - read the actual
  requirements list, not just the title.
- **level / years of experience** - often stated explicitly ("10+ years...")
  where LinkedIn postings frequently leave this implicit.
- **comp band** - shown on the card and again near the top of the detail page
  (`£X - £Y per annum` or `per day` for contract roles); "Competitive salary"
  means undisclosed, not zero - don't penalise comp fit for those, flag comp
  unknown per the scorer's existing handling.
- **apply channel** - Reed's own "Apply now" (managed on Reed, `reed-easy-apply`)
  vs postings that redirect to an external ATS - the detail page's apply
  button target tells you which; record the real host when it's an external
  ATS redirect, same as any other source.
- the canonical `reed.co.uk/jobs/<slug>/<jobId>` URL.

## Politeness and safety

- One tab, sequential navigations, a second or two between them - same pacing
  discipline as LinkedIn.
- Read-only: never click "Apply now", "Save", or "Create alert" on the user's
  behalf. Never dismiss/report listings.
- The account belongs to the user (signed in via Google); anything that
  changes account state - saved jobs, alerts, applications - is out of bounds
  for this skill. Alerts are a click-through step for the user, not something
  this skill sets up silently.
