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

Needs: Notion and Google Drive connected (setup prompts you). To fill in and
send applications: Claude Duet, or the Claude extension for Chrome. Gmail and
Supabase recommended. On Team and Enterprise plans an owner may need
to allow adding marketplaces. The CV renderer installs `fpdf2` and
`python-docx` the first time it runs.

## Start here

Say **"set up Cueversa"**. You'll see your first matching jobs in about 10
minutes:

1. Connect Notion (your job board) and Google Drive (your CVs and application
   folders). Claude shows you a connect button for each.
2. Upload your CV. Claude reads it and checks a short summary with you.
3. Tell it your field, the roles you want, where you want to work and your pay
   floor. It suggests sensible defaults for your field; you just confirm.
4. Pick two or three places to look for jobs. LinkedIn is optional.
5. Set up job alerts (recommended): Claude connects your Gmail, agrees the
   searches with you, and switches on daily LinkedIn alerts (or walks you
   through it on your phone). From then on it reads every alert email, opens
   each job, and picks the ones worth applying to. If the alerts don't arrive,
   your daily summary tells you why.
6. Claude runs a first search and shows you the best matches on your board.

Then add extras whenever you like, each explained in plain words first:

- a deeper chat about your experience, for better tailored CVs;
- your application details, so Claude can fill in forms;
- Gmail, so replies from employers update your board;
- Supabase, a free database that stops you applying to the same job twice;
- a way for Claude to fill in and send applications: **Claude Duet** if you have
  it, otherwise **the Claude extension for Chrome** (setup walks you through
  installing it in about a minute). Without either, Claude still prepares every
  application for you to send yourself;
- better LinkedIn searches and daily alerts;
- a routine that runs everything for you every day. **If you have Claude
  Duet**, Cueversa gives you a ready-made routine to paste into Duet: it then
  searches, applies in its own cloud browser and watches your email, with your
  computer off.

### Claude Duet

If you have Claude Duet (included in Pro, Max, Ultra and Team plans in most
countries), setup suggests running Cueversa there. To get it, download the
Claude Duet app from the App Store or Google Play, or open claude.ai/duet, and
sign in with the same Claude account. Duet asks you before each application goes
out, unless you set a rule saying it doesn't need to. Sites that need you signed in, such as
LinkedIn search, switch to their email alerts, since Duet's browser isn't signed
in to your accounts.

### Do I need Supabase?

No. Only Notion and Google Drive are required. Without Supabase, Cueversa checks
your Notion board for repeats before carding or applying. That works well for a
few applications a day; it misses more reposted jobs, and you should avoid
running two Cueversa routines at the same moment. Every report says which mode
it used. You can add Supabase later in about 2 minutes, and Claude walks you
through it.

## Skills

| Skill | What it does |
|---|---|
| `setup` | Connect apps, build the foundations, curate the CV, set targets |
| `fetch-jobs` | Search your chosen channels; check repeats and deal-breakers; mark each job Apply, Skip or Needs you |
| `review-alerts` | Read your job-alert emails, open every job, and mark each one Apply, Skip or Needs you |
| `apply-pack` | The CV builder: tailored, checked CV and application folder for every job marked Apply (or one role you name) |
| `apply` | Submit Ready to Apply cards through guest ATS forms with Claude in Chrome |
| `replies` | Move cards from hiring-team emails: interviews, rejections, offers |
| `provide-update` | Log one email or interview transcript by hand, with a debrief |
| `digest` | End-of-day summary, plus an email of roles behind signup walls |
| `weekly-review` | Numbers, conversion, what is working, reconciliation, proposals |
| `autopilot` | Run the whole loop now, or install it as scheduled tasks |

## How the routines split the work

Each routine does one job, at its own times, so a slow step never holds up the
others: finding jobs (or, in the focused set, separate routines for company job
pages, job alerts, other boards and sign-in sites) only decides Apply, Skip or
Needs you; the CV builder then prepares the Apply jobs; the apply routine sends
them; replies, a daily summary and a weekly review run on their own. The daily
summary flags any job marked Apply that still has no CV after a day.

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
