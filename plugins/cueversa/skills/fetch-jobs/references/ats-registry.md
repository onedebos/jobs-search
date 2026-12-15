# ATS registry: the primary source

Search engines rank on index age, so web search surfaces requisitions that are
dead or months old. Cueversa's primary discovery is the employer's own ATS feed,
read directly. `ats-registry.json` in the Cueversa Drive folder lists the boards
to scan and remembers each board's last result. It is meant to grow every run.

## File shape

`../assets/ats-registry.template.json`. Each board:

```json
{"employer": "Acme", "provider": "greenhouse", "token": "acme", "priority": "high",
 "lanes": ["lane_solutions"], "last_scan": "2026-12-10T09:47Z",
 "last_coverage": "SOURCE_COVERAGE_COMPLETE", "full_feed": true, "last_failure": null}
```

## Order of work each run

1. **Retry first**: every board whose last scan was `SOURCE_COVERAGE_INCOMPLETE`
   (`full_feed: false`) or carried a `last_failure` goes to the front of the
   queue. A board that was incomplete yesterday must not drift to the back.
2. Then `priority: "high"`, then oldest `last_scan`, then the rest.
3. Scan `run.boards_per_ats_sweep` boards (default 20). Not all of them.

## The extraction contract

Scripted HTTP to ATS hosts is usually blocked from the sandbox, and WebFetch
summarises, so it truncates big feeds. Every feed fetch must demand
machine-readable output with no prose:

```
First line exactly: TOTAL_IN_FEED=<n>
Then one line per job: job_id|title|location|<true publication field>|updated_at|url
Last line exactly: LINES_EMITTED=<n>
```

Convert the lines to the triage input
`{"provider","token","employer","declared_total","rows":[...]}` and run:

```
python3 scripts/ats_triage.py --config "$CUEVERSA_CONFIG" --today <YYYY-MM-DD> < feed.json
```

## Completeness is not optional

If `TOTAL_IN_FEED` and `LINES_EMITTED` disagree, or the provider cannot paginate
and the board is big, the board is `SOURCE_COVERAGE_INCOMPLETE`. Never report
"no fresh roles" for such a board as a confirmed negative.

- **Lever** pages with `&limit=50&skip=N`: page until a short page returns.
- **Greenhouse** can be partitioned through `/departments` or `/offices`.
- **Ashby and Workable** cannot be paged: a big board is simply incomplete and
  must be labelled so.

## Date semantics: the most important rule here

`updated_at` is an edit, not a publication. Gate only on the true publication
field: Greenhouse `first_published`, Lever `createdAt` (epoch ms), Ashby
`publishedAt`, Workable `published_on`. Where no true publication date exists
(SmartRecruiters, Teamtailor, Pinpoint, EU-hosted Greenhouse), freshness is
UNVERIFIED: neither fresh nor stale. Never manufacture a date. One real
Greenhouse posting had `first_published` three months before its `updated_at`.

**Greenhouse is two-stage.** The list endpoint has no `first_published`. Filter
title and location on the list, then fetch the per-job detail endpoint for the
survivors only, then gate on `first_published`.

## Endpoints

| Provider | List | Detail / JD |
|---|---|---|
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/<token>/jobs` | `https://boards-api.greenhouse.io/v1/boards/<token>/jobs/<id>` (job-boards.greenhouse.io often 403s) |
| Lever | `https://api.lever.co/v0/postings/<token>?mode=json&limit=50&skip=<n>` | `https://jobs.lever.co/<token>/<id>` |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/<token>?includeCompensation=true` | `https://jobs.ashbyhq.com/<token>/<id>` |
| Workable | `https://apply.workable.com/api/v1/widget/accounts/<token>` | `https://apply.workable.com/<token>/j/<shortcode>/` |
| SmartRecruiters | `https://api.smartrecruiters.com/v1/companies/<token>/postings` | posting `ref` URL |
| Teamtailor | the board's careers page | the job page |

## After triage

Every shortlisted row goes to `cueversa_api.resolve_existing_role` before any JD
read (see `shared/supabase-layer.md`). Then the normal per-role order in the
fetch-jobs skill.

## Growing the registry

Web search is secondary and is used to find boards, not roles:
`site:jobs.ashbyhq.com <lane term> <city>`, `site:job-boards.greenhouse.io <lane
term> <city>`, `"jobs.lever.co" <sector> careers`. A new board token is verified
by fetching its feed with the extraction contract, then added. A lead from any
other source (alerts, a leads sheet, a post) that reveals an unknown board adds
it too.

## Write-back, every run

Before the report: write `ats-registry.json` back to Drive with `last_scan`,
`last_coverage`, `full_feed` and `last_failure` for every board touched, plus
every verified new board. Keep the old file, retitled `(superseded <UTC>)`. If
the registry is too big to relay in one write, write an addendum file
`ats-registry-addendum-<UTC>.json` and merge addenda into the base on the next
run that has room. If Supabase is connected, also call
`cueversa_api.upsert_ats_board(name, provider, url, status)` per board scanned.
