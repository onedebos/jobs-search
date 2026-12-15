# Source recipe: any job board (generic)

Used for every `job_board` channel in `config.channels` that has no dedicated
recipe in this folder. Dedicated recipes (LinkedIn, Reed, outsideir35, JobServe,
CWJobs) take precedence where they exist.

## Access

- `access: webfetch`: fetch each saved search URL with WebFetch. Ask for
  machine-readable output: one line per listing, `title|employer|location|posted|listing_url`,
  and a final `LINES_EMITTED=<n>` line.
- `access: chrome`: open the saved search in a new tab with Claude in Chrome,
  read the result list with the page-reading tool, close the tab when done.
- A fetch that returns a block page, a CAPTCHA or an empty shell: do not retry
  with other tools. If the channel has `alerts_alternative`, say in the report
  that email alerts would be the reliable route for this board. Record
  `last_failure` on the channel.
- Never sign in, never create an account, never solve a CAPTCHA. If the board
  only shows listings after login and the user's browser is not signed in,
  report it.

## Discovery

1. Sort newest first where the board allows it. Read only the result list.
2. Keep listings inside the rolling window, in lane (title keywords from
   `profile.role_categories`), and in an accepted location.
3. For each survivor, find the employer's own posting: follow the board's
   "apply on company site" link, or search the employer's careers page or ATS
   for the same title. Record both URLs: the board URL as a source, the
   employer URL as the canonical JD.
4. Supabase `resolve_existing_role` with every identity (the employer URL as
   `canonical_url` if it names one requisition; the board URL as a second
   `canonical_url` if it is role-specific; the fingerprint).

## Agencies

Boards carry many agency listings with the employer hidden. Card as
"<agency> (agency, end client hidden)"; direct employer is then not a
reachability signal; never collapse agency cards by employer.

## Report line

`<channel label>: N listings seen, N in lane and window, N already known (named),
N JDs read, N carded, N promoted, failure: <none | reason>`.
