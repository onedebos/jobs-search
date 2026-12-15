# The Supabase layer: identity, reservation, claim, logging

Supabase is the **sole authority** for one question: has this role already been
discovered, carded, claimed or applied for? Notion stays authoritative for
everything a human reads. The schema is `migration` in
`shared/supabase/cueversa_v2_migration.sql`; setup installs it.

Call only `cueversa_api.*` functions, through the Supabase connector's
`execute_sql`, passing `config.identity.supabase.project_id` explicitly on every
call. Never touch `cueversa_private` tables directly, and never touch any other
Supabase project. One statement per call; never combine two api calls in one
multi-statement SQL string.

If Supabase is not connected (`identity.supabase.project_id` is null), use the
Notion fallback at the bottom of this file and say "dedupe: Notion fallback" in
the report. If Supabase IS configured but a call errors, that is a blocker for
that role: flag the card `Needs manual review` with the error. **Never fall back
to searching Notion because a Supabase call failed.**

## run_id and logging

At the start of every run: `run_id = '<task-slug>-' || <UTC timestamp>`, then

```sql
select cueversa_api.log_run_start('<run_id>', '<task name>', '<sourcing|application|replies|review|digest>');
```

After each source: `cueversa_api.log_scan_result(run_id, source, found, new, duplicate, error)`.
At the end, whatever happened: `cueversa_api.log_run_finish(run_id, status, summary, null)`.

## Identities

Build every identity you can for a role:

| type | key | notes |
|---|---|---|
| `ats_requisition` | `ats:<provider>:<job id>` e.g. `ats:greenhouse:4050484009` | strongest |
| `canonical_url` | the role-specific JD URL | must name one requisition |
| `fallback_fingerprint` | `fallback:<company>|<role title>|<location>` | suspect-match only |

A `canonical_url` is never a search page, a results page, a company-wide Lever
or Ashby listing, a bare Workday tenant or a generic careers page. The database
rejects these and returns them in `rejected_identities` with a reason such as
`search_url_not_jd`. **Rejected identities are never silent**: write one line in
the card Notes per rejected identity and its reason, and never retry a rejected
one as `canonical_url`. If no identity survives, create nothing and list the
role under "needs manual review: no usable identity".

## Before spending a JD read

```sql
select * from cueversa_api.resolve_existing_role('[{"type":"canonical_url","key":"..."},{"type":"fallback_fingerprint","key":"..."}]'::jsonb);
```

`found = true`: stop. Do not score, pack or card. Report it as already known,
naming company, role and `status`. A different requisition at an employer that
already has a role is **not** a duplicate.

## After every hard gate passes, before carding

```sql
select * from cueversa_api.reserve_or_resolve('<identities>'::jsonb, '<company>', '<role title>', '<location>', '<run_id>');
```

Handle the result in this order:

1. `is_new = true`: proceed, create the Notion card.
2. `is_new = false` and `reclaimed = true` and `status = 'reserved'`: this run
   reclaimed an expired reservation. Proceed, create the card.
3. `is_new = false`, not reclaimed: duplicate. No second card. Report as known.
4. `conflict_type` is `identity_conflict` or `alias_ownership_conflict`: block.
   No role, no card. Flag `Needs manual review` quoting `conflict_type` and
   `conflict_role_id`.
5. `conflict_type` is `possible_repost` or `possible_duplicate`: may proceed,
   but only as a separately identified card flagged `Needs manual review`
   naming the suspected match. Never merge.

**The winning reservation creates the Notion card, never the other way round.**
Immediately after the card exists:

```sql
select * from cueversa_api.confirm_notion('<role_id>', '<run_id>', '<notion_page_url>', '<notion_page_id>');
```

- `ok:true, created:false` is idempotent success, not an error.
- Card creation itself failed: `cueversa_api.release_reservation(role_id, run_id)`.
- Card created but `confirm_notion` failed: leave the card exactly as created,
  call `cueversa_api.record_reconciliation_checkpoint('<task>_confirm_notion_failed', 'failed', '{"role_id":..,"notion_page_id":..,"run_id":..,"cause":..}')`
  and stop that role. A card is never deleted automatically.

## Promotion mirrors immediately

The instant a card's Notion Status becomes Ready to Apply, in the same step:

```sql
select * from cueversa_api.update_status('<role_id>', '<run_id>', 'ready_to_apply', '<task>_promotion: packed and promoted');
```

If that fails, keep the Notion promotion, record a
`<task>_promotion_mismatch` checkpoint, and list it in the report under
"Supabase promotion mismatches".

Status mapping, Notion to Supabase: Identified and Backlog to `backlog`, Ready to
Apply to `ready_to_apply`, Applied to `applied`, Recruiter Call to
`recruiter_call`, Interview to `interview`, Offer to `offer`, Closed to `closed`
(a reason is required). Identified/backlog is a known vocabulary mapping, never
drift.

## Applying (cueversa:apply only)

1. `cueversa_api.resolve_role_by_notion_page(page_id)` returns `found, role_id,
   status, is_canonical`. Not found: proceed on Notion alone, flag
   `Needs manual review` with one line. `is_canonical = false`: never claim or
   submit from that card; flag it and move on.
2. Notion says Ready to Apply but Supabase says `backlog`: Notion wins. Repair
   with `update_status(role_id, run_id, 'ready_to_apply', 'notion_authoritative_repair')`
   before claiming. Any other non-ready status is a hard stop.
3. Claim immediately before loading the pack, for the card in hand only:
   `cueversa_api.claim_application_by_notion_page(page_id, run_id)`. Anything
   other than `claimed` is a hard stop for that card.
4. Any failure after the claim and before a confirmed submission:
   `cueversa_api.release_application(role_id, run_id)`.
5. Confirmed submission and Notion set to Applied:
   `cueversa_api.complete_application(role_id, run_id, 'applied')`.
6. Submission confirmed but the Notion write or `complete_application` failed:
   never re-submit. Fix Notion by any means that works and record a
   `apply_completion_mismatch` checkpoint.
7. At every gate decision: `cueversa_api.log_application_attempt(role_id, run_id,
   channel, outcome, blocker_reason, detail)` with outcome one of `submitted`,
   `form_ready`, `blocked`, `needs_review`, `execution_capability_gap`,
   `account_wall`, `not_claimable`.

## Replies

Resolve with `resolve_role_by_notion_page`. Write Notion first, then mirror with
`update_status`. A mirror failure is recorded as a `replies_mirror_failed`
checkpoint and never hides a real outcome from Notion. The replies sweep never
calls `reserve_or_resolve`.

## Notion fallback (no Supabase)

Query the board for every card (all statuses) with Company, Role, JD URL and
Status, and run `python3 skills/fetch-jobs/scripts/dedupe_key.py classify` per
`skills/fetch-jobs/references/dedupe.md`. A `suspect` match against a card at
Applied or beyond is a hard stop. There is no reservation or claim in this mode,
so never run two Cueversa tasks against the board at the same time.
