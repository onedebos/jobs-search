# Cueversa 2

A job-search pipeline for any field and any role, running on your own Notion,
Google Drive, Gmail and Supabase, with Claude doing the work: finding roles on
the channels you choose, checking them properly, tailoring a CV that never
invents anything, applying where it is safe to, and keeping your board in step
with your inbox. A nurse, a teacher, an accountant and a software engineer set
it up the same way and get different lanes, boards, credentials checks, CV
conventions and LinkedIn filters.

## Install

**In the Claude app (web or desktop)**

1. Open **Plugins** in the sidebar, then **Add** > **Add marketplace**.
2. Enter `onedebos/jobs-search` (or `https://github.com/onedebos/jobs-search`).
3. Open the **Cueversa** plugin from that marketplace and add it.
4. In a new chat, say **"set up Cueversa"**.

**In Claude Code**

```
/plugin marketplace add onedebos/jobs-search
/plugin install cueversa@cueversa
```

Then say "set up Cueversa".

No download or zip file is needed: Claude reads the plugin straight from this
repository, and picks up updates from it.

Needs: Notion and Google Drive connected (setup prompts you); Gmail, Supabase
and Claude in Chrome recommended. On Team and Enterprise plans an owner may need
to allow adding marketplaces. The CV renderer installs `fpdf2` and
`python-docx` the first time it runs.

## Start here

Say **"set up Cueversa"**. Setup will:

1. Check which apps are connected and show you a connect card for each missing
   one (Notion, Google Drive, Gmail, Supabase), plus how to add Claude in Chrome.
2. Create your Job Pipeline board, Drive folders and the Supabase dedupe layer.
3. Build your master CV and evidence bank with you through a short interview.
4. Fill your answer bank (contact details, right to work, pay, screening answers).
5. Pick your field (or two, if you are changing careers) and suggest lanes,
   levels, the credentials employers will ask for, and CV conventions for your
   field and country. You keep, edit or drop every suggestion.
6. Ask which channels to watch: LinkedIn is one option, alongside your field's
   own boards (for example NHS Jobs, Tes, jobs.ac.uk, eFinancialCareers),
   alert emails from any board, recruiters and agencies, employers' careers
   pages and ATS feeds, a leads sheet or an RSS feed. You can add any other.
7. If you use LinkedIn, suggest the filters to turn on for each target role
   (date posted, experience level, job type, on-site or remote, Under 10
   applicants, In your network, and industry where it helps), build the saved
   searches with you, and offer to turn them into daily alerts.
8. Set locations and pay floor, offer a first run, and offer to schedule the loop.

## Skills

| Skill | What it does |
|---|---|
| `setup` | Connect apps, build the foundations, curate the CV, set targets |
| `fetch-jobs` | Source from your chosen channels; dedupe; gate; score; pack; promote |
| `apply-pack` | Build a tailored, gated application pack for one role or the top of the queue |
| `apply` | Submit Ready to Apply cards through guest ATS forms with Claude in Chrome |
| `replies` | Move cards from hiring-team emails: interviews, rejections, offers |
| `provide-update` | Log one email or interview transcript by hand, with a debrief |
| `digest` | End-of-day summary, plus an email of roles behind signup walls |
| `weekly-review` | Numbers, conversion, what is working, reconciliation, proposals |
| `autopilot` | Run the whole loop now, or install it as scheduled tasks |

## How it decides

- **Never cards a role whose job description it has not read**, on the
  employer's own page.
- **Supabase decides duplicates**, by requisition, before any effort is spent.
- **Hard gates**: location, skills you genuinely lack, a mandatory licence or
  registration you do not hold, dead or stale listings, roles you said you never
  want. A years-of-experience bar never blocks.
- **Fit Score sorts; it never gates.** Promotion needs a named piece of your
  evidence, reachability (fresh, few applicants, direct employer, a
  connection), and a form that needs no account.
- **CVs are rewritten, never invented.** Every bullet cites the evidence-bank
  lines it came from, every number must appear there, and `cv_quality.py` must
  pass before anything is promoted.
- **Portals that need an account** (health service, government, school and
  some board portals): roles are still found, checked and packed, then sent to
  you in one end-of-day email so you can register and apply in one sitting.
- **It never** creates accounts, handles passwords, solves CAPTCHAs, guesses a
  legal answer, or sends email on your behalf beyond what you switch on.

## Changing things later

Say "change my job channels", "add Indeed alerts", "stop checking Reed",
"change my LinkedIn filters", or "I'm switching to product management".
Scheduled tasks read your config every run, so they pick the change up.

## Upgrading from 1.x or 2.0

Install 2.0, then say "set up Cueversa" once. Setup finds your existing config,
board and Drive folder, adds the new pieces (Supabase layer, saved views,
answer-bank sections, cv_rules.json, ATS registry, field pack, channels and
LinkedIn saved searches) and leaves your data alone. Older board property names
(`Tech Stack`, `IR35`, `Sector`) keep working.
Remove the older Cueversa plugin entries afterwards so only one set of skills is
active. Existing scheduled tasks keep working; `autopilot schedule` can replace
their long prompts with short ones that point at these skills.

## Layout

```
shared/            rules every skill reads: pipeline rules, CV standard, channels,
                   LinkedIn filters, connectors, and the Supabase migration
skills/<name>/     one folder per skill, with its scripts, references and templates
```
