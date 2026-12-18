# Notion Job Pipeline board

Setup creates this once. Skills never add properties on the fly except where a
skill says so. Create properties in this order so the table reads left to right.

## Properties

| # | Property | Type | Options / notes |
|---|---|---|---|
| 1 | `Role` | title | Job title |
| 2 | `Company` | text | Employer, or "X (agency, end client hidden)" |
| 3 | `Status` | select | Identified, Backlog, Ready to Apply, Applied, Recruiter Call, Interview, Offer, Closed |
| 4 | `Priority` | select | High, Medium, Low (P1, P2, P3 in Notes) |
| 5 | `Type` | select | Perm, Contract |
| 6 | `Location` | text | e.g. "London (hybrid, 2 days)", "Remote UK" |
| 7 | `Fit Score` | number | 0-10 from score.py. A sort key, never a gate |
| 8 | `ATS Score` | number | Supported requirement coverage % from cv_quality.py |

Property names are read from `identity.notion.property_map` when a board uses older or custom names (for example `Tech Stack`, `IR35`, `Sector`), so existing boards keep working.
| 9 | `Role Category` | select | One option per `profile.role_categories[].notion_option`, plus Other |
| 10 | `Role Track` | multi-select | Optional finer tags inside a lane, set by the user in setup (e.g. Acute, Community; Paid Social, SEO) |
| 11 | `Skills` | multi-select | Seeded from `profile.skills` (tools, systems, methods, clinical skills, languages); add options as JDs demand. Boards created by Cueversa 1.x call this `Tech Stack`: keep that name rather than renaming |
| 12 | `Comp (est.)` | text | As stated; label estimates "estimated" |
| 13 | `Day Rate` | number | Contract roles, as advertised |
| 14 | `Contract Terms` | select | Only if the user takes contracts. UK users: Outside IR35, Inside IR35, Unknown (1.x boards call this `IR35` with Outside, Inside, Unknown). Elsewhere, whatever terms matter to them, or omit the property |
| 15 | `Source` | select | One option per enabled channel's `notion_source` (see `shared/channels.md`), plus Referral and Direct Employer/ATS. Setup adds an option whenever a channel is added. Sourcing uses only existing options and never invents one mid-run |
| 16 | `JD URL` | url | The employer's own posting |
| 17 | `CV Variant` | url | The tailored CV PDF in Drive |
| 18 | `Folder` | text | `Career/NNN_Company_Role` |
| 19 | `Recruiter / HM` | text | Named people from emails |
| 20 | `Follow-up Plan` | text | CHANNEL / CONTEXT / ACTION / WATCH |
| 21 | `Next Follow-up` | date | |
| 22 | `Last Touch` | date | |
| 23 | `Date Applied` | date | Set only on confirmed submission |
| 24 | `Notes` | text | Brief, per pipeline-rules section 10 |
| 25 | `Application Flags` | multi-select | Missing tailored CV, Application blocked, External registration required, Needs manual review, Submitted, Rejected, Form Ready |
| 26 | `Industry` | multi-select | Optional, from `profile.industries` (1.x boards call this `Sector`) |
| 27 | `Decision` | select | Apply, Skip, Needs you. Set by sourcing; the CV builder packs `Apply` cards. Older boards get this property added once by setup |
| 28 | `Decided` | date | When the Decision was set; the 24-hour stranding check uses it |

## Saved views (create all five, record their view:// URLs in config)

| View | Filter | Sort | Used by |
|---|---|---|---|
| Unevaluated Backlog | Status in (Backlog, Identified) and Fit Score is empty | created ascending | fetch-jobs backlog arrears, weekly review |
| Ready to Apply | Status = Ready to Apply, Application Flags does not contain External registration required or Needs manual review | Fit Score descending | apply |
| Active and Applied | Status in (Applied, Recruiter Call, Interview, Offer) | Last Touch descending | replies, digest |
| Sync | all cards | Last Edited descending | weekly review's Supabase sync |
| To build | Decision = Apply, Folder is empty, Application Flags does not contain External registration required | Decided ascending | CV builder, digest stranding check |

## Status lifecycle

```
Identified / Backlog -> Ready to Apply -> Applied -> Recruiter Call -> Interview -> Offer -> Closed
```

- Sourcing creates and re-touches only Identified and Backlog cards, and
  promotes to Ready to Apply.
- Only the apply worker sets Applied, and only on a confirmed submission.
- Only replies and provide-update move Applied cards forward or close them.
- A card flagged `Application blocked` with a quoted gate is finished work, not
  an arrears item. An empty Fit Score does not prove a JD was never read: check
  the page body before calling a card unexamined.

## Measurement traps (for reviews)

1. Cards correctly blocked at a hard gate are never scored, so they sit in the
   Unevaluated Backlog view forever. Count them separately from real arrears.
2. Applications the user sends themselves (for example LinkedIn Easy Apply) are
   invisible to the board unless reconciled. Conversion figures cover carded
   roles only; say so.
