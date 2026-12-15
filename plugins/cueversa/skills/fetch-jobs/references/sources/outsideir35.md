# Source recipe: outsideir35.org.uk

UK contract source (enable through `contract_lane.sources`), feeding `lane_ic_swe_sre_devops` (SRE / Cloud /
DevOps / Software Engineer contract roles). A UK contract-tech board whose
whole premise is IR35 status: every listing on it is outside IR35 by the
site's own framing, so no separate IR35 check is needed for anything sourced
here. No login is required to browse or read listings.

## Access check (preflight)

Open `https://outsideir35.org.uk/jobs` in a browser tab (the browser (Claude in Chrome `navigate`)
or `WebFetch` both work - the site renders server-side content even without
JS, unlike some other contract boards). A working load shows a "NEW jobs"
count and a list of role cards. If the page is blank or errors, skip this
source and report it, the same as any other source failing preflight - do not
retry with a different tool or URL (see `jobserve_attempted_and_skipped` below
for why that matters).

## No URL-based keyword search - read the feed, filter yourself

Unlike LinkedIn or the ATS-search family in `web-search.md`, this site has no
query-string search. The "Edit Filters" control on the page is client-side
JS (skill-tag checkboxes, distance, rate, work type), not a URL parameter, so
it cannot be driven by navigation alone. Two ways to work it, in order of
preference:

1. **Read the unfiltered feed, sorted newest-first (the default).** It is
   short enough (roughly 100-130 open roles at a time) to read in full and
   classify by title/skill-tag text yourself, the same way `web-search.md`
   classifies a search result. This is the normal path.
2. **If the feed has grown too large to read in one pass**, use
   the browser to click "Edit Filters" and tick the relevant
   skill tags before reading - relevant tags for this lane: `SRE`, `DevOps`,
   `Platform Engineering`, `Cloud Engineering`, `Kubernetes`, `Terraform`,
   `AWS`, `Azure`, `GCP`. Sort by `Date`. Filter clicks are not stable enough
   to hardcode coordinates - read the page, find the checkbox by its visible
   label, and click that.

## Reading a listing card

Each card in the feed shows: title, a skill-tag line, location, work type
(`On-site` / `Hybrid` / `Remote`), day rate (or "Rate not stated"), posting
date, and either an `Apply` or an `Unlock` action.

**`Unlock` means skip it, unconditionally.** It gates the listing (and
usually the employer/agency identity and any direct apply path) behind
sign-in. Creating an account or signing in is permanently prohibited across
this whole system - never attempt to unlock a listing, never treat it as a
"try later" item. Only source listings that already show a direct `Apply`
action in the unfiltered card.

For anything with `Apply`: click "Info" to open the full posting for the JD
body, must-have skills and the real apply destination. The `Apply` button on
the list card and the one on the Info page usually route to an external
URL - an agency's own site, the employer's ATS, or in some cases a LinkedIn
job post. Follow it to get the canonical apply URL and identify which apply
channel it actually is (ATS host, LinkedIn, agency portal) using the same
channel classification as every other source - this site is a discovery
layer, not its own apply channel.

## Role-category classification for this source

Nearly everything on this board is a UK day-rate contract, which is the
`lane_ic_swe_sre_devops` lane's whole reason for existing (see
`profile.role_categories` for the tag and its evidence). Set
`job["role_category"] = "lane_ic_swe_sre_devops"` for a title/skill-tag match
against that lane's `title_keywords`, the same explicit-set rule the other
lanes use - never leave it to auto-match alone if the title is ambiguous
(e.g. "AI Tech Lead", "Data Engineer" are not this lane even though they
appear on this feed).

The board carries plenty of roles outside this lane too (Data Engineer,
Business Analyst, UX Research, Project Manager, Salesforce, SAP). Score and
card them under whatever lane genuinely fits, or leave `role_category` unset
if none does - do not force everything from this source into the new lane
just because the source was added for it.

## Dedupe and liveness

Dedupe as normal against the board (JD URL host+path, normalised
company|role). This site re-lists the same requisition under a fresh "Today"
date periodically, and some cards' `Apply` link routes to a LinkedIn post
that may itself already be on the board from `linkedin` or
`linkedin-email-alerts` - check both the outsideir35.org.uk URL and the
resolved apply-destination URL against the dedupe key set before carding.

Run the same liveness gate as `web-search.md` (`references/liveness.md`)
on the resolved apply URL before trusting it, since the destination is
usually a third-party page this source does not control.

## jobserve.com: attempted, not wired up

`jobserve.com` was also requested as a source on 2026-09-24. It returned a
fully blank page - no HTML content, no rendered elements - on both a plain
`WebFetch` and a live, logged-in browser render via the browser (Claude in Chrome `navigate`).
JobServe is a legacy board (est. 1993) running at a much-reduced footprint;
it may be down, bot-blocking automated fetches, or simply broken for this
account. It is **not** an active source. Do not enable it as a channel or
attempt to scrape it again without first confirming with the user that the
site is reachable and what a working search URL looks like from his own
browser.
