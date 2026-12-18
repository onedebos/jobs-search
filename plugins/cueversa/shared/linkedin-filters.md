# LinkedIn filters: what to turn on, by field and situation

Setup uses this to suggest LinkedIn Jobs filters for each of the user's lanes,
build saved searches, and (with the user's yes) turn each into a LinkedIn job
alert. The LinkedIn Jobs sourcing run uses the saved searches.

LinkedIn changes its filters from time to time and some (salary, Under 10
applicants) are not shown to every member or in every region. **Always apply
filters by clicking them in the LinkedIn UI with Claude in Chrome, then copy the
URL LinkedIn produces.** Never assemble a search URL from memory: LinkedIn
treats its URL parameters as hints and they drift.

## The filters

| Filter (as labelled in LinkedIn) | Options | Default suggestion |
|---|---|---|
| Keywords | Job title words, OR between variants, quotes for exact phrases | One search per lane group: `"solutions engineer" OR "solutions architect"` |
| Location | City, region, country, or "Remote" with a country | Home base for on-site and hybrid; country for remote |
| Distance | Radius around the location | Set from `profile.location_rules` commute; tight for on-site fields |
| Date posted | Any time, Past month, Past week, Past 24 hours | **Past 24 hours** for scheduled runs (fresh roles, small applicant pools); Past week in slow fields or quiet seasons |
| Experience level | Internship, Entry level, Associate, Mid-Senior level, Director, Executive | The level the user is, plus one above if they are stretching. Never more than two levels |
| Job type (Employment type) | Full-time, Part-time, Contract, Temporary, Volunteer, Internship, Other | From the user's answer: Full-time, plus Contract or Temporary if they take them |
| On-site/Remote | On-site, Hybrid, Remote | Only what the location rule allows; hybrid is not remote |
| Easy Apply | On or off | **Off** by default. Easy-Apply-only roles are not promoted (pipeline-rules section 6) unless `apply.allow_easy_apply` is true |
| Under 10 applicants | On or off | **On** for one search per lane (it is the strongest reachability signal); keep a second search without it so good roles are not missed |
| In your network | On or off | **On** for one search per lane: these are referral paths. Note named connections on the card |
| Company | Specific employers | For a dream-employer search, mirror the ATS registry list |
| Industry | LinkedIn industry list | Only when the user's field is industry-bound (healthcare, education, government, legal). Otherwise leave off: it filters out good roles at companies classified oddly |
| Job function | LinkedIn function list | Useful for broad titles ("manager", "analyst") to keep the function right |
| Title | Normalised title list | Prefer keywords; use Title only when keywords return too much noise |
| Salary | Bands (where shown) | At or just under `profile.comp_floor`. Many postings have no salary, so keep one search without it |
| Sort by | Most relevant, Most recent | **Most recent** for scheduled runs |

## Suggestions by situation

- **Fresh and reachable (default for every lane):** Past 24 hours, Most recent,
  Under 10 applicants, right experience level, Easy Apply off.
- **Referral search:** In your network on, Past week, no applicant filter.
- **Dream employers:** Company filter with the target list, Past week, Most recent.
- **Career changer:** one level lower than current seniority plus the current
  level; keywords for the target role and for "transferable" titles.
- **Early career:** Entry level and Internship or Associate; Past week; Under 10
  applicants on.
- **Executive:** Director and Executive; Past month (fewer, slower postings);
  In your network on; many roles are never posted, so keep LinkedIn posts and
  recruiters as channels.
- **Contract and interim:** Job type Contract (and Temporary); Past 24 hours;
  day-rate terms are checked on the JD, not by filter.
- **Remote:** On-site/Remote set to Remote and Location set to the user's
  country, so roles that hire only elsewhere drop out. Still check each JD.
- **Location-bound fields** (clinical, teaching, hospitality, construction,
  trades): On-site plus a tight Distance; Industry filter on; LinkedIn is usually
  a secondary channel behind the field's own boards (see the field pack).

Each field pack in `skills/setup/assets/field-packs.json` has a `linkedin` block
with suggested experience levels, job types, workplace options and a note. Start
there, then apply the situations above.

## Building the saved searches in setup

For each lane (or lane group), in Claude in Chrome:

1. Open LinkedIn Jobs, type the keywords and location, run the search.
2. Click the suggested filters one by one; confirm each appears as applied.
3. Copy the page URL. Save it in `config.channels` under the `linkedin_jobs`
   channel as `{"name": "<lane> fresh", "url": "<copied URL>", "filters": [...labels]}`.
4. Read the first page of results and tell the user how many roles and how
   relevant they look. Adjust once if it is clearly too broad or too narrow.
5. Ask whether to turn it into a LinkedIn job alert (the "Set alert" toggle on
   the results page) with daily email. Alerts feed the `linkedin_alerts_email`
   channel through Gmail, which works even when the computer is off. Toggle it
   only after the user says yes.

Without Chrome (or in Claude Duet, whose browser is not signed in to LinkedIn),
walk the user through creating each search and alert themselves, one per
message, with the exact keywords and filter names to tap (setup Phase 4g), and
ask them to paste the search link back if they want it saved.

## Show the user a short plan, not this table

In setup, present one line per lane, for example:

> **Staff nurse (acute):** "staff nurse" OR "registered nurse", within 10 miles of
> home, Past 24 hours, Associate and Mid-Senior level, Full-time and Part-time,
> On-site, Industry: Hospitals and Health Care, Most recent. Plus a second search
> with Under 10 applicants. Alert: daily email.
