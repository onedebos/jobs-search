---
name: setup
description: Guided setup for Cueversa, for any field or role. Prompts the user to connect Notion, Google Drive, Gmail, Supabase and Claude in Chrome; builds the job board, Drive folders and Supabase dedupe layer; curates a CV and evidence bank by interview; picks a field pack and suggests lanes, levels, credentials and CV conventions; lets the user choose which job channels to watch (LinkedIn, field boards, alerts, recruiters, careers pages, sheets); suggests LinkedIn filters and alerts per lane; and offers to schedule the loop. Use to set up or get started, change field or target roles, add or remove job channels, change LinkedIn filters, or re-check connections. Re-runnable.
---

# setup: connect, build the foundations, curate the CV

Interactive only. Setup asks questions; nothing else in Cueversa does. Read
`../../shared/talking-to-the-user.md` first and follow it in everything the user
sees. Then `../../shared/connectors.md` and `../../shared/pipeline-rules.md`.

## How setup runs: quick start first, then level up

People should see real jobs on their board within about 10 minutes, before
being asked for anything optional. So setup has two parts.

**Quick start (about 10 minutes, everyone):**

1. Connect Notion and Google Drive only (Phase 0, required part).
2. Make the board and folders (Phase 1, steps 1 and 2).
3. Read their CV and turn it into the facts Cueversa may use (Quick CV, below).
4. Field, target roles, where they want to work and their pay floor (Phase 4a,
   4b and 4c, essentials only: recommend from the field pack and ask the user to
   confirm in one or two taps).
5. Pick two or three places to look for jobs (Phase 4d, short version: recommend
   the best two for their field, offer "show me more").
6. **Job alerts to your email (recommended)**, Phase 4g: LinkedIn job alerts for
   most fields, plus alerts from any board they picked that offers them. This
   includes connecting Gmail, which alerts need. Skippable, but recommend it:
   "This is the easiest way to keep new jobs coming in every day."
7. A first search, limited to a few sources, and show what was found.

Open with: "I'll get you set up in about 10 minutes, and you'll see your first
matching jobs at the end. We can add the extras after that." Make a short task
list with those seven steps.

**Level up (after they've seen results, one at a time, each optional):** offer a
menu with one line on what each gives them, recommended order first:

- "Tell me more about your experience" (the full CV interview, Phase 2 steps 3
  to 7): better tailored CVs.
- "Get applications ready to send" (the answer bank, Phase 3): needed before
  Cueversa fills in any application form.
- "Watch my inbox" (Gmail): moves jobs along when employers reply.
- "Never apply to the same job twice" (Supabase, Phase 0b): extra protection,
  most useful when applying to lots of jobs.
- "Fill in and send applications for me": sets up how forms get filled
  (Phase 0c: Claude Duet if they have it, otherwise the Claude extension for
  Chrome) and the auto-submit choice (Phase 4f). Offer this straight after
  "Get applications ready to send", since one is no use without the other.
- "Better LinkedIn searches" (Phase 4e), if they use LinkedIn.
- "Run it for me every day" (Phase 5, scheduling). If the user has Claude Duet,
  or might, recommend "Run it in the cloud with Claude Duet" here instead: no
  computer needs to stay on, and Duet fills in forms in its own browser. See
  `../../shared/claude-duet.md`.

The user can stop after the quick start and come back any time by saying "set up
Cueversa" again.

If a config already exists (resolve it per pipeline-rules section 1), say in one
line what is already set up, re-check the apps, and offer the level-up menu
showing which items are done. Never start over on top of an existing setup.

## Quick CV (part of quick start)

1. Ask them to upload their CV or paste it, or share it from Drive.
2. Parse it into `assets/master-cv.template.json` and write `cv-copy.md` from
   their own CV lines, unchanged: their own words are safe to use as facts.
3. Show a three-line summary ("I can see 6 years in acute nursing, most recently
   at X, plus mentoring students. Is that right?") and fix anything they correct.
4. Write minimal versions so everything downstream works: `cv-lanes.md` with a
   DEFAULT headline and summary taken from their own CV (their summary or
   headline, trimmed to 50 to 65 words, shown to them for a yes), and
   `cv_rules.json` with the spelling locale for their country, the field pack's
   keyword bank, named terms and headings. Leave the deeper interview, extra
   lanes and barred claims for level up, and tell them tailored CVs get better
   after the interview.

## Phase 0: connect the apps

Goal in the quick start: Notion and Google Drive connected. The other apps are
offered in level up, never pushed during the quick start.

1. **Check silently** what is connected, per `connectors.md` ("How to check").
   Use ToolSearch for deferred tools before deciding anything is missing, then
   make one cheap read per app to confirm it answers.
2. **Required apps.** If Notion or Google Drive is missing, explain in one line
   each ("Notion holds your job board; Google Drive keeps your CVs and
   application folders"), then `SearchMcpRegistry` and one `SuggestConnectors`
   call so they get connect cards. Wait, then re-check. Without both, stop and
   say why.
3. **Mention the optional ones once**, in a short list with one plain line each,
   and say they can add them after seeing their first jobs:

   - Gmail: "lets me spot interview invites and rejections and update your board"
   - Supabase: "a free database that stops me applying to the same job twice"
   - Claude extension for Chrome: "lets me fill in and send application forms
     for you" (needed for this unless they use Claude Duet)
   - Claude Duet, if they have it: "runs all of this in the cloud and fills in
     forms in its own browser, so your computer doesn't need to be on"

4. **When the user picks one in level up**: Gmail and Supabase through
   `SearchMcpRegistry` and `SuggestConnectors`; the Chrome extension through the
   step-by-step install in Phase 0c.
5. **Gmail account check** (when Gmail is connected). Read which address it is
   signed in as. If it is not the address they put on applications, say so
   simply and offer to reconnect Gmail with that address.

Record results in config `connectors_checked` with today's date.

## Phase 0c: who fills in the forms (level up)

To fill in and submit applications, Cueversa needs a browser it can use. There
are two ways, and the user needs one of them:

1. **Claude Duet**, if they have it: forms are filled in Duet's own cloud browser
   and their computer can be off. Follow `../../shared/claude-duet.md`.
2. **The Claude extension for Chrome**, for everyone else: Claude fills in forms
   in their own Chrome, on their computer.

Ask "Do you use Claude Duet?" (if not already answered). If yes, go to Duet. If
no, say it plainly, then prompt the install:

> "Without Claude Duet, I need the Claude extension for Chrome to fill in and
> send applications for you. It lets me use Chrome on your computer, the same
> way you would. It takes about a minute to install."

Then, one step per message:

1. "Open Google Chrome on your computer. (If you don't have Chrome, download it
   from google.com/chrome first.)"
2. "Go to the Chrome Web Store and search for **Claude**. Install the extension
   made by Anthropic, then pin it to your toolbar."
3. "Click the Claude icon in Chrome and sign in with the same Claude account
   you're using now."
4. "Tell me when that's done and I'll check I can see your Chrome."

Then verify: load the Claude in Chrome tools with ToolSearch and call the tab
context (or list-connected-browsers) tool. If it answers, say "I can see your
Chrome now, so I can fill in applications for you." If not, say what to check in
plain words (Chrome open, extension signed in to the same account, the computer
awake) and offer to try again; never mark it as done until the check succeeds.
Record `connectors_checked.claude_in_chrome` with today's date and set
`runtime.browser_order` to `["claude_in_chrome"]`.

Tell them the one habit that matters: "Applications go out when Chrome is open
on your computer. If it's closed, I'll keep them ready and send them next time."

If they decline both Duet and the extension: Cueversa still finds jobs and
prepares every application (tailored CV, answers, notes) and marks each one
"ready for you to send". Say so, and that they can add the extension any time by
saying "set up Cueversa".

## Phase 0b: Supabase, explained simply (level up)

Only when the user chooses it. Explain first, in their words:

> "Supabase is a free online database. I'd use it to keep a list of every job
> I've seen, so I never send you the same job twice or apply to it twice, even
> when the company reposts it. Without it I check your Notion board instead,
> which works but misses some reposts. Setting it up takes about 2 minutes."

Then walk them through, one step per message, checking each before the next:

1. "Go to supabase.com and sign up (free). Sign in with Google is quickest." Wait.
2. "Now connect it to Claude: tap the Supabase card below." (`SearchMcpRegistry`
   with `["supabase"]`, then `SuggestConnectors`.) Wait, then re-check.
3. List their projects. No projects: "I'll create one called Cueversa on the free
   plan. OK?" Only create after a yes. Supabase may ask for a cost confirmation
   even on the free plan: show it, explain it plainly, and proceed only on yes.
   If they have projects: recommend a new one just for Cueversa.
4. Install the database (Phase 1 step 3) and say "Done. From now on I'll check
   every job against this list before doing anything with it."
5. If their board already has jobs, offer to copy them in (Phase 1 step 4): "so I
   know about the jobs you already have. This takes a few minutes."

If anything fails, say so plainly and reassure them: "No problem, I'll keep
using your Notion board to spot repeats. We can try again any time."

## Phase 1: build the integrations

Do each step lazily: find before create.

1. **Drive folders.** Find or create a `Cueversa` folder with `cv/` and `packs/`
   inside. Record the three folder ids in `identity.drive`.
2. **Notion board.** Find a database titled `Job Pipeline`, else create it with
   the schema in `../fetch-jobs/references/notion-board.md`, then create the five
   saved views and record their `view://` URLs in `identity.notion.views`. If an
   existing board lacks properties or options, add them once and say so. If it
   uses older names (`Tech Stack`, `IR35`, `Sector`), keep them and record them
   in `identity.notion.property_map` instead of renaming.
3. **Supabase layer** (if connected). Check whether `cueversa_api` already exists
   (`select 1 from pg_namespace where nspname='cueversa_api'`). If not, apply
   `../../shared/supabase/cueversa_v2_migration.sql` with `apply_migration`
   (name `cueversa_v2`). The migration is idempotent, so re-applying it on an
   upgrade is safe. Verify with one read-only call:
   `select * from cueversa_api.resolve_existing_role('[{"type":"fallback_fingerprint","key":"setup|check|ok"}]'::jsonb)`
   which must return `found = false`. Record `identity.supabase.project_id`.
4. **Backfill an existing board** (only when the board already has cards and
   Supabase is new). Offer it; it can take a while. For each card, build
   identities from its JD URL and Company/Role/Location, `reserve_or_resolve`
   with `run_id = 'setup-backfill-<UTC>'`, `confirm_notion`, then `update_status`
   to the card's mapped status (Closed needs a reason, use "backfill"). Report
   conflicts, never merge them.
5. **Activity log** (optional). If the user wants telemetry, find or create an
   `Activity Log` database (Event title, Skill, Count, Outcome) and set
   `telemetry.enabled`.

## Phase 2: curate the master CV and evidence bank

The master CV is the record of what the user has done, built **with** them.

1. **Ingest** a CV from Drive, an upload or pasted text, or start empty.
2. **Parse** into `assets/master-cv.template.json`. Every role, bullet, skill and
   evidence item gets an id. Mark each bullet's confidence (clean, check,
   partial) and raise flags for gaps and bullets with no metric. **Never score
   or grade the CV.**
3. **Review section by section.** The user can confirm, edit, add a new entry
   (fresh id, `source: "manual"`) or remove one. Show a rendered view with
   `../apply-pack/scripts/render_cv.py` when they want to see it as a document.
   Never silently rewrite their prose.
4. **Evidence interview.** For each flag, ask targeted questions: unquantified
   bullets first, then claimed skills with no evidence, then omissions ("what do
   people ask you for that is not on your CV?"). Each answer becomes an
   evidence entry, folded in only after the user accepts it.
5. **Write the evidence bank** `cv-copy.md` from the confirmed master CV using
   `assets/cv-copy.template.md`: one `[id]` per bullet and evidence item. This is
   the only text a tailored CV may draw on.
6. **Lanes.** Lanes are confirmed in Phase 4a and 4b; if running in order, do a
   first pass now from the field pack's suggested lanes and revisit after 4b. For each chosen lane, draft a
   headline and a 50 to 65 word summary from the bank, show it, and keep only
   what the user approves. Save as `cv-lanes.md` (`assets/cv-lanes.template.md`).
   Mark bullets that should appear only in one lane (for example a claim that is
   true but only relevant to forward deployed roles) in `cv_rules.lane_only_ids`.
7. **CV rules.** Build `cv_rules.json` from `assets/cv_rules.template.json`:
   spelling locale from their country, skills not held (from the answer bank
   screeners), claims the user wants permanently barred, skills mentioned but
   not evidenced (`unverified`), named tools, systems and clients from the bank
   (`named_term_hints`), and the field's keyword bank and required headings
   (Phase 4b). Academic CVs: raise `max_words`.
8. **Save** `master-cv.json` and a rendered copy to `cv/`, and `cv-copy.md`,
   `cv-lanes.md`, `cv_rules.json` to the Cueversa root. The rendered copy is
   generated from the JSON and never edited in place.

## Phase 3: answer bank

Fill `assets/answer_bank.template.json` with the user, in this order, asking only
what the CV does not already answer:

1. Identity: full name, **application email** (goes on every form), alerts email
   if different, any addresses never to use, phone, city, postcode, LinkedIn,
   and whichever profile links their field uses (GitHub, portfolio, Behance,
   publications page).
2. Work authorisation: right to work in their country, sponsorship now and in
   future, visa type and expiry if any, nationality. These are legal answers:
   take them exactly as stated.
3. Availability, salary expectation text (a range), contract day rate if
   relevant, salary history policy.
4. Fact bank: years of professional experience, years in the field, years
   managing, team size, and the field's own figures (years post-registration,
   PQE, quota attainment). Honest figures; never stretched.
5. Technology screeners: walk the common screening technologies for their lanes
   and record Yes, Some or No. Every No also goes into `cv_rules.not_held`.
6. Cover letter policy (never, only when required, always) and two or three
   motivation themes in their words.
7. Demographics policy (default most privacy preserving).

Save `answer_bank.json` to the Cueversa root.

## Phase 4: field, targets, channels and rules

Cueversa works for any field and any role. Nothing here assumes tech. Use
AskUserQuestion with short choices wherever the answers can be listed.

### 4a. Field and industry

1. From the CV and a quick question ("What kind of roles are you going for
   next?"), pick the closest pack or packs in `assets/field-packs.json`. Career
   changers may need two: the field they are leaving (evidence) and the one they
   are entering (targets). Unsure or unusual: use `general` and build from their
   answers.
2. Show the pack's suggested lanes, titles and level ladder in one short list.
   The user keeps, renames, removes or adds. Pack content is a suggestion only;
   write only what they confirm.
3. Ask for industries they want or want to avoid (`profile.industries`), and
   their country, which sets CV conventions (cv-writing-standard section 5a) and
   the spelling locale.

### 4b. Roles and lanes

1. Target titles grouped into lanes (role categories) with title keywords, a
   Notion option and a CV lane each, and a P1/P2/P3 order. Write
   `profile.role_categories`, `profile.searches`, `profile.search_groups`.
2. `profile.level_sweet_spot` and `profile.level_ladder` from the pack, adjusted
   to the user's actual grading system (bands, grades, titles).
3. `profile.term_aliases` and `profile.direct_channels` from the pack.
4. Derive `profile.evidence_bank` (tag, strength, one-line text) from
   `cv-copy.md`; the user confirms strengths.
5. Copy the pack's `keyword_bank`, `named_term_hints` and `cv_norms.headings`
   into `cv_rules.json` (`keyword_bank`, `named_term_hints`,
   `required_headings`), after the user confirms the headings.

### 4c. Credentials and hard rules

1. **Credentials**: walk the pack's `credential_gates` and ask which the user
   holds and whether each is active. Write `profile.credentials_held` and
   `answer_bank.credentials`. A registration number is stored only in the
   answer bank, and only if the user wants forms filled with it.
2. **Location**: home base, country, relocation, on-site days at home base,
   places too far for on-site work, remote scope. Fill
   `profile.location_rules` including the accept and reject term lists.
3. **Pay**: permanent floor and currency; day-rate or hourly floor if they take
   contracts or shifts. UK contract users: ask whether to require explicit
   "Outside IR35" before promotion (recommended yes); everyone else, ask which
   contract terms must be stated, if any.
4. **Negative signals**: offer the pack's examples, take only what they confirm,
   and add their own.

### 4d. Channels: where to look

LinkedIn is one option among many, and it is optional.

1. Build a shortlist from `assets/channels-catalog.json`: the pack's suggested
   channels, filtered to the user's region, plus `ats_registry` and
   `careers_pages` where employers in their field use them. Mark each with what
   it needs (Chrome, Gmail) and whether applications there need an account.
2. Ask with a multi-select: "Which of these should I check for you?" Then ask
   for anything else: boards they already use, a recruiter or agency, a
   community channel, a sheet, an RSS feed. Add those as custom channels with
   the closest kind.
3. For each chosen board channel, build its saved search(es) with the user: open
   the site (WebFetch or Chrome per `access`), run their search, apply the
   filters they want, and copy the URL the site produces. Never invent a search
   URL format.
4. For each `email_alerts` channel, find the sender addresses in Gmail (or ask
   the user to set up alerts on that board first and come back).
5. Write `config.channels` per `../../shared/channels.md` and add each channel's
   `notion_source` as a Source option on the board.
6. **ATS registry seed**, if `ats_registry` is chosen: ask for 10 to 30 employers
   they would love to work at, find each one's ATS board with `site:` searches
   per `../fetch-jobs/references/ats-registry.md`, verify the feed and add it.
   Employers on Workday, iCIMS or bespoke pages go into `careers_pages` instead.

### 4e. LinkedIn filters (if LinkedIn is chosen)

Follow `../../shared/linkedin-filters.md`.

1. For each lane, propose a plan in one line: keywords (OR between title
   variants), location and distance, Date posted, Experience level, Job type,
   On-site/Remote, Easy Apply off, and Industry or Job function only where the
   field calls for it; plus a second search with Under 10 applicants and a
   referral search with In your network. Start from the pack's `linkedin` block.
2. The user adjusts. With Chrome: build each search in LinkedIn by clicking the
   filters, copy the resulting URL into the `linkedin_jobs` channel, and report
   how many results the first page shows. Without Chrome: give the user the
   checklist and ask them to paste the URLs back.
3. Alerts: handled in Phase 4g (usually already done in the quick start).
4. Easy Apply: explain that Easy-Apply-only roles are carded but not promoted
   unless they turn on `apply.allow_easy_apply`. Suggest turning it on only in
   fields where Easy Apply is the norm (see the pack's note).

### 4g. Job alerts to your email (quick start, recommended)

Alerts bring new jobs to the user's inbox every day, and Cueversa reads them,
opens each job, and decides which are worth applying to. They need Gmail.

**Explain first:**

> "I'd like to set up job alerts, so LinkedIn emails you new jobs that match
> what you want every day. I'll read those emails, open each job, and pick out
> the ones worth applying to. It takes a few minutes."

**1. Gmail first.** If Gmail is not connected, connect it now (one plain line on
why: "so I can read the job alert emails"), via `SearchMcpRegistry` and
`SuggestConnectors`. Check which address it is signed in as. Alerts go to the
email on their LinkedIn account: ask "Is that the email your LinkedIn account
uses?" If not, either they reconnect Gmail with that address, or they change the
email address in their LinkedIn settings to the one Gmail is connected to.
Record it as `answer_bank.identity.alerts_email`. Without Gmail, say plainly that
alerts would arrive but Cueversa could not read them, and offer to do this later.

**2. Agree the searches.** For each lane, one line per alert, from
`../../shared/linkedin-filters.md` and the field pack's `linkedin` block:
keywords (OR between title variants), location and distance, experience level,
job type, on-site or remote, Easy Apply off. Usually one or two alerts per lane,
and no more than about six in total, so the emails stay readable. The user
adjusts in one or two taps.

**3. Create the alerts.**

- **With the Claude extension for Chrome, signed in to LinkedIn:** for each
  agreed search, open LinkedIn Jobs, enter the keywords and location, click the
  filters, check they show as applied, switch on "Set alert", choose daily and
  email if LinkedIn offers the choice, and copy the search URL into the
  `linkedin_jobs` channel. Tell the user each one as it is done ("Alert 1 of 4
  is on: Staff Nurse near Southwark"). Switch alerts on only after the user said
  yes in step 2.
- **With Claude Duet, or without Chrome:** neither browser is signed in to their
  LinkedIn, so walk them through it on their own phone or computer, one alert
  per message: "Open LinkedIn and go to Jobs. Search for **"staff nurse" OR
  "registered nurse"** in **London**. Tap **All filters** and choose: Date posted
  **Past 24 hours**, Experience level **Associate** and **Mid-Senior**, Job type
  **Full-time**. Show results, then switch on **Set alert**. Tell me when it's
  on." Give exact words and filter names to tap; nothing to interpret. If they
  want, they can paste the search link back so it is saved too.

**4. Record and enable.** Enable the `linkedin_alerts_email` channel with
LinkedIn's alert senders, and set `alerts_expected_since` on it to today with the
number of alerts created. Do the same for any other board alerts they set up
(`board_email_alerts`, with that board's sender).

**5. Say what happens next:** "Your first alert emails usually arrive within a
day. Each time I run, I'll read them, open every job, and add the good ones to
your board. If nothing arrives by tomorrow, I'll tell you why."

### 4f. Applying

1. **Auto-submit**: explain plainly that the apply worker can click Submit under
   their name when every gate passes, or stop at Form Ready for them to press
   it. Ask which. Set `apply.auto_submit` and `apply.authorized_on` only on an
   explicit yes. Email applications: draft (default) or send.
2. Timezone, and whether the end-of-day digest may email them roles stuck
   behind account walls (`run.account_wall_email`, sent only to their own
   application address). In fields where most applications are on portals
   (health service, government, schools), recommend yes.

Write `cueversa.config.json` to the Cueversa root on Drive and to
`~/.cueversa/config.json` for this session.

## Changing things later

"Change my job channels", "add <board>", "stop checking Indeed", "change my
LinkedIn filters", "I'm switching fields", "add a lane": re-run only 4a to 4e as
needed, update the config, cv_rules and board options, and if scheduled tasks
exist, say which task will pick the change up (they read the config each run,
so no task edits are needed unless a new channel needs Chrome or Gmail and no
existing task has it).

## Phase 5: first run and schedule

1. **First search (quick start step 6).** Run `cueversa:fetch-jobs` on the
   channels just chosen, capped at a few sources and about 5 job descriptions,
   so cards appear within minutes. Say beforehand: "I'll look for jobs now. This
   takes a few minutes." Show the best three in plain words with why each fits.
   In the quick start, roles are carded and scored but not packed unless the
   user asks: packing needs the fuller CV work in level up.
2. **Scheduling (level up).** First ask how they want it to run, recommended
   option first:
   - "In the cloud with Claude Duet" (if they have it or can get it): follow
     `../../shared/claude-duet.md`: set `runtime.mode` to `duet`, switch
     sign-in-only channels to their email alerts, and give them the filled-in
     routine to paste into Duet. Stop here; no scheduled tasks are created.
   - "Scheduled routines in Claude" (works for everyone): continue below.
   - "Only when I ask": set `runtime.mode` to `manual`; nothing is scheduled.

   Then ask which set (`run.schedule_profile`), standard first:
   - "Standard": one search routine for cloud sources (and one for sites that
     need your sign-in, if any), a CV builder, applications, replies, a daily
     summary and a weekly review. Recommended for most people.
   - "Focused": search split into separate routines that each do one job:
     company job pages, a job alerts review, other job boards, and sites that
     need your sign-in. Best when they watch many sources, or when one search
     routine keeps running out of time.

   For scheduled routines, offer to install the recurring loop with `cueversa:autopilot` ("schedule").
   Show the proposed tasks and times from
   `../autopilot/references/scheduling.md`, grouped by the channels the user
   chose and adapted to what is connected: no Gmail means no replies task and no
   email-alert channels; no Chrome means Chrome-only channels are skipped and the
   apply task is offered as "prepare forms only".

## Finish

Quick start finishes with what they care about: the jobs found ("I found 5 jobs
that fit. Here are the top 3, and they're all on your board."), where the board
is, and the level-up menu. Level-up steps each finish with one line on what
changed and what is next. Never finish with a list of technical settings.

## Re-running

Re-running detects the existing config (Drive first) and updates only what
changed. A Phase 0 re-check is always cheap and always offered: connectors
expire, and a scheduled run cannot ask the user to reconnect.

## Log the run

If `telemetry.enabled`, append one row: Event `setup`, Skill `cueversa:setup`,
Outcome one line. Never CV text or personal data.
