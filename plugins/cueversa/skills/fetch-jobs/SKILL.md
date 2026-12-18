---
name: fetch-jobs
description: Source new roles in any field into the Notion job pipeline, then pack and promote the ones that qualify. Works the channels the user chose (employer ATS feeds, careers pages, LinkedIn Jobs, posts and alerts, field-specific boards, other boards' alert emails, recruiters, leads sheets, RSS, web search); dedupes every role against Supabase before reading its JD; applies the hard gates including credentials; scores; packs a tailored CV; and promotes to Ready to Apply. Clears the oldest unevaluated backlog cards each run. Use to fetch or source jobs, scan a channel, add or check a channel, evaluate a pasted job link, or when a scheduled sourcing task fires. Never applies.
---

# fetch-jobs: discover, dedupe, gate, score, pack, promote

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

This skill owns sourcing, qualifying, dedupe, packing and promotion. It
**never applies**: it stops every qualifying role at Ready to Apply for
`cueversa:apply`.

Read first: `../../shared/pipeline-rules.md` (the rules),
`../../shared/supabase-layer.md` (dedupe protocol), `../../shared/connectors.md`
(what to do when an app is missing).

## Inputs

- **No argument / scheduled**: a full run over the enabled `config.channels`.
- **A channel id or name** ("ats", "NHS Jobs", "Indeed alerts"): that channel
  only.
- **A channel kind** ("email_alerts", "chrome channels"): every enabled channel
  of that kind. The focused routines use this (see
  `../autopilot/references/scheduling.md`).
- **"Add <board> as a channel"**: hand over to `cueversa:setup` section 4d for
  that one channel, then run it once.
- **A job URL or pasted JD**: evaluate that one role through the same per-role
  order, then report the verdict.
- A scheduled task's prompt may assign a slice (for example "ATS registry and
  web search only", or "lane groups by the clock"). Follow the slice.

## Phase 0: preflight

1. Resolve config and assets per pipeline-rules section 1. No config: stop,
   "no config, run cueversa:setup".
2. Check connectors silently. Record which are missing for the report's first
   line. Never prompt in a scheduled run.
3. Supabase: `run_id = 'fetch-jobs-<slice>-<UTC timestamp>'`, `log_run_start`.
4. If telemetry is on, write a "run started" row before any browser work.

## Phase 0B: clear backlog arrears (every run, before fresh sourcing)

Sourcing adds cards faster than they get evaluated, so each run first works the
oldest down. Hard cap `run.backlog_arrears_per_run` (default 5). Zero is a valid
result.

1. **Held-but-qualifying cards first**: Backlog or Identified, created in the last
   10 days, Fit Score 6.0 or higher, whose Notes say they were held only for "not
   yet packed", "freshness unverified" or "reachability unchecked". Re-check the
   unchecked signals for real and promote any that now pass.
2. Then the Unevaluated Backlog view: cards with **empty Application Flags**,
   oldest first. A card flagged Application blocked or Needs manual review was
   evaluated and parked on purpose: leave it.
3. Each gets exactly the per-role order below, starting from its stored JD URL.
   JD unreachable: Notes "JD unreachable, cannot evaluate", flag Needs manual
   review.

Never reconsider a card held for a hard gate, an account wall, a dead listing or
a duplicate.

## Phase 1: discovery before depth

Windows are rolling, never calendar days: each source covers the hours since
the previous successful run of that source (24 hours by default), measured
from this run's start. Where a source filters coarsely, query wide and drop
items whose own timestamp falls outside the window.

Do every assigned source's **discovery** first, reading only result lists (title,
company, location, link, age). Screen by lane, location and freshness, and drop
known roles through `resolve_existing_role`. Only then rank the survivors
(P1 first, strongest evidence match first) and spend JD reads, at most
`run.jd_reads_per_run`. If time runs short, stop reading JDs; never skip a
remaining source or search group. Record a count for every source, even zero.

Channels come from `config.channels` (see `../../shared/channels.md`), worked
in their listed order, skipping any with `enabled: false` or whose access needs
an app that is not connected this run. A scheduled task may assign a slice (for
example "only channels with access webfetch or ats"). Recipes:

- `ats`: `references/ats-registry.md`, retry incomplete boards first, extraction
  contract, `scripts/ats_triage.py`.
- `job_board`: a dedicated recipe in `references/sources/` where one exists
  (`linkedin.md`, `reed.md`, `outsideir35.md`, `jobserve.md`, `cwjobs.md`),
  otherwise `references/sources/generic-board.md`, using the channel's saved
  searches.
- `email_alerts`: `references/sources/linkedin-email-alerts.md` for LinkedIn,
  otherwise `references/sources/email-alerts.md`. Open every role in a digest.
- `social`: `references/sources/linkedin-posts.md` for LinkedIn posts; the same
  pattern for any other feed.
- `recruiters`, `careers_page`, `sheet`, `rss`, `community`, `web_search`: as
  `../../shared/channels.md` describes. Sheet rows: validate every row's URL
  yourself; the sheet's own match reasons and freshness are hints, never facts.
  If no tool can write the sheet back, append one JSON line per processed row
  to a Drive file `cueversa-leads-import-log.json` and list each row with its
  intended status in the report. Never touch other tabs of a shared workbook.
- Channels with `account_wall: true`: source, gate, score and pack as normal,
  then card at Backlog with External registration required (never promoted).

After each channel, write `last_success` or `last_failure` back to that channel
in the config (batch the config write at the end of the run), and
`log_scan_result` with the channel id as the source name.

### Lane groups and rotation (searches that cannot all run every time)

Search by lane group with OR between near-identical titles, from
`profile.search_groups`, instead of one query per title. Pick groups by the
clock so every lane is covered daily with no stored cursor:

- `D` = UTC day of year; `S` = run slot (0 before 12:00 UTC, 1 before 18:00,
  else 2); `K = D * slots_per_day + S`.
- Groups for this run: `((K * 3 + j) mod G) + 1` for `j = 0..n-1` (G = number of
  groups, n = groups per run, default 3). Skip repeats by taking the next.
- State D, S, K and the groups chosen at the top of the report, plus the groups
  not covered this run.

## Per-role order (never skip ahead)

1. **Read the complete JD** on the employer's page and record its canonical URL
   (pipeline-rules section 3).
2. **Liveness**: `scripts/liveness.py`; check for a repost before calling it
   dead.
3. **Dedupe in Supabase** before spending more effort: build identities,
   `resolve_existing_role`. Found: stop, report as known with its status. Also
   compare sibling requisitions at the same employer by title and location: a
   repost under a new requisition id of a seat already applied to or closed is
   a duplicate.
4. **Hard gates** (pipeline-rules section 4), including (f) credentials. Contract
   roles: where `contract_lane.require_explicit_terms` is set, the listing must
   state those terms explicitly; otherwise card with Contract Terms Unknown and
   flag for manual confirmation.
5. **Score**: build `job.json` (role_category, signal_tags, negative_hits,
   jd_text verbatim, jd_must_haves quoted from the JD) and run
   `python3 scripts/score.py --config "$CUEVERSA_CONFIG" < job.json`. Write the
   number to the Fit Score property. A low skills match next to a strong
   evidence match is flagged `skills_match_may_be_artifact`: card it Needs manual
   review rather than rewriting the extraction.
6. **Reserve, card, confirm**: `reserve_or_resolve`, handle the five outcomes,
   create the Notion card (fields below), `confirm_notion`.
7. **Decide.** Set the card's Decision per pipeline-rules section 6:
   - `Apply`: criteria 1 to 4 hold. Notes name the evidence match, the
     reachability signals and how they were checked, and the honest gap.
     Status stays Backlog until the CV builder promotes it.
   - `Skip`: a gate failed or the role is not worth it; the one-line reason.
   - `Needs you`: arguable, a suspected duplicate, or a required question the
     answer bank cannot answer; say exactly what is needed from the user.
   Account walls: Decision `Apply` is fine if the role is good, plus the flag
   External registration required and the portal line (they go to the
   account-wall email, not the CV builder's queue).
8. **Build only if this run is allowed to.** By default sourcing stops at the
   decision and the CV builder (`cueversa:apply-pack`, build mode) packs and
   promotes. Pack in this run only when `run.decide_and_build_same_run` is true,
   when the user evaluates a single job by hand, or when they ask.

### Card fields

Property names via `identity.notion.property_map` where the board uses older
ones. Role, Company, Status, Priority, Type (Contract only for contract roles),
Location, Fit Score, Role Category (`role_categories[].notion_option`), Role
Track if the user uses it, Skills (only terms genuinely in the JD), Comp (est.)
or Day Rate as stated, Contract Terms where relevant, Industry if used, Source
(the channel's `notion_source`, an existing option only), JD URL (employer
canonical), Level as stated in the JD (in Notes if no property),
Notes per pipeline-rules section 10 (including date, P1/P2/P3, evidence match,
reachability signals and how they were checked, honest gap, ATS requisition id,
rejected identities if any).

## Phase 7: write-backs

- `ats-registry.json` per `references/ats-registry.md`.
- Leads-sheet import log if any rows were processed.
- Supabase `log_scan_result` per source, then `log_run_finish`.

## Report (compact, numbers first)

0. Connectors missing this run; rotation line (D, S, K, groups searched, groups
   not covered) if groups were used.
1. Backlog arrears: pulled, promoted, held, unreachable.
2. **Marked Apply** (waiting for the CV builder): company and title, link, type
   and contract terms, pay (stated or estimated), location, priority, how well
   it matches and why, the honest gap. Then Skip and Needs you counts, with
   Needs you items listed. Or a plain zero stated as either "nothing
   fresh matched in fully scanned sources" or "coverage incomplete".
3. Channel accounting, one line per channel: seen, already known (each named with company,
   role, Supabase status), JDs read, carded, promoted.
4. ATS boards scanned, and boards with incomplete or failed coverage with the
   reason. This is what separates a real zero from a blind spot.
5. Held at Backlog with reasons; account walls with portal URLs.
6. Freshness-unverified candidates and what happened to each.
7. Required form questions with no answer in the answer bank, verbatim.
8. Arguable gates, one line each.
9. Defects: a pack whose PDF did not reach Drive (if this run packed);
   Supabase promotion mismatches; "no usable identity" roles.
10. New ATS boards added; leads-sheet rows needing a manual status update.
11. Channels skipped (app not connected, disabled) or failing, with the
    reason, and any board that blocks automated reads where its email alerts
    would work better.

Report rejected roles as counts. Name individual ones only when they reveal a
systemic problem. Weekend and holiday zeroes are normal.
