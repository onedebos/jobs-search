# Running Cueversa with Claude Duet

Claude Duet is Claude's always-on cloud agent. It checks the user's connected
apps (email, calendar) every few hours, runs routines, and has its own **cloud
browser**. When the user has Duet, Cueversa can run entirely in the cloud: no
computer left on, no Chrome open, no tasks tied to their laptop.

Facts change; check https://support.claude.com/en/articles/17631495 when unsure.
As of December 2026: Duet is included in Pro, Max, Ultra and Team plans in most
countries (not Free), and Team owners can turn it off for their organisation.
Users get it from the App Store (iPhone, Mac) or Google Play (Android), or at
claude.ai/duet on the web. Skills and connectors on the
account carry over to Duet, so Cueversa's skills are available there once the
plugin is added.

## What changes when Duet runs Cueversa

| Job | Without Duet | With Duet |
|---|---|---|
| Finding jobs on cloud channels (company job pages, boards that allow reading, alert emails, sheets) | Scheduled tasks | Duet routines |
| Reading replies and alert emails | Gmail connector in a scheduled task | Duet's own email check-ins, through the same Gmail connector |
| Filling in and submitting application forms | Claude extension for Chrome on the user's computer | **Duet's cloud browser**: works while the computer is off |
| Sites that need the user to be signed in (LinkedIn posts, LinkedIn's signed-in search, some boards) | Chrome on the user's computer | The cloud browser is not signed in to the user's accounts. Use the site's email alerts instead (LinkedIn job alerts, board alerts), or keep one computer-based task for these |
| Approvals | Scheduled task's approval setting | Duet asks before important actions such as sending or submitting. The user approves in the Duet app, or sets a standing rule in Duet's Settings > Rules if they want submissions to go without asking |

Everything else is identical: the same skills, rules, gates, CV checks and
board. Duet is a place for Cueversa to run, not a different Cueversa.

## How a skill knows it is running in Duet

- `config.runtime.mode` is `"duet"` (set in setup), and
- the session has a cloud browser (a browser that runs on Anthropic's servers,
  sometimes called the remote browser) rather than, or as well as, the Claude
  extension for Chrome.

When both are true, the browser order for forms is: **cloud browser first**,
then Claude in Chrome only if the cloud browser cannot do a step (for example it
cannot upload a file) and Chrome happens to be reachable. Never assume the cloud
browser can upload files: check on first use, and if it cannot, record an
`[EXECUTION CAPABILITY GAP]` per `skills/apply/references/blockers.md`.

The cloud browser is a clean browser: no saved passwords, no signed-in sessions.
That suits Cueversa's rules, which already forbid creating accounts and signing
in. Guest application forms (Greenhouse, Lever, Ashby, Workable,
SmartRecruiters, Teamtailor, many employer forms) need no sign-in.

## Setting Duet up (setup, level up: "Run it in the cloud with Claude Duet")

Explain first, in plain words:

> "If you have Claude Duet, it can run your whole job search in the cloud. It
> checks your email every few hours, fills in application forms in its own
> browser, and you don't need to leave your computer on. It's included in Pro,
> Max, Ultra and Team plans in most countries."

Then:

1. Ask: "Do you use Claude Duet?" Options: "Yes", "No, but I'd like to try it",
   "No". If "try it": "Download the Claude Duet app from the App Store (iPhone or
   Mac) or Google Play (Android), or open claude.ai/duet on the web. Sign in with
   the same Claude account, then come back and say 'set up Cueversa'." If Duet
   is not available on their plan or account yet, reassure them: the normal
   setup does everything, with their computer handling forms, and they can
   switch to Duet later by saying "set up Cueversa" again.
2. If yes: set `runtime.mode` to `"duet"` in the config.
3. Switch channels that need the user's own browser sign-in to their email-alert
   equivalent where one exists (for example LinkedIn Jobs search to LinkedIn job
   alert emails), with the user's yes. Keep the original channel disabled, not
   deleted. **Make sure the alerts actually exist:** if they were not created
   earlier, walk the user through creating them on their own phone or computer
   (setup Phase 4g, "With Claude Duet, or without Chrome"), and check Gmail is
   connected to the address LinkedIn emails.
4. Ask which times suit them (offer the defaults below in one tap), then give
   them the filled-in routine to paste into Duet (below). Do not create
   computer-based scheduled tasks for the same work; if some already exist,
   offer to pause them so nothing runs twice.
5. Explain approvals once: "Duet will ask you before it submits an application.
   Tap approve in the Duet app. If you'd rather it submit without asking when
   every check passes, you can add a rule in Duet's settings." Auto-submit still
   also needs `apply.auto_submit` set through setup.

## The routine to paste into Duet

Setup writes this out **filled in** for the user: their timezone, the times they
chose, and which parts apply (no "Applications" part if they have not given
their application details yet; no "Replies" part without Gmail). Show it in one
copyable block and say: "Open Claude Duet, paste this, and it will set up your
job search routine. You can change the times later by asking Duet." Also save it
to the Cueversa Drive folder as `cueversa-duet-routine.md` so they can find it
again.

Keep it short: the rules live in the plugin, and every run reads the config from
Drive.

```
Please set up my Cueversa job search routines (times are <TIMEZONE>):

1. Review job alerts: every day at <TIME_ALERTS>, use the Cueversa
   review-alerts skill. Read my new job alert emails, open every job, and mark
   each one Apply, Skip or Needs you on my board. Don't build CVs or apply.

2. Find jobs: every day at <TIME_A> and <TIME_B>, use the Cueversa fetch-jobs
   skill on my other enabled job channels. Mark each job Apply, Skip or Needs
   you. Don't build CVs or apply.

3. Build CVs: every day at <TIME_BUILD_1> and <TIME_BUILD_2>, use the Cueversa
   apply-pack skill in build mode on every job marked Apply that has no CV yet.
   Don't apply.

4. Apply: every day at <TIME_C> and <TIME_D>, use the Cueversa apply skill on
   my Ready to Apply jobs, using your own browser. Ask me before each
   submission. Tell me what went out and anything that needs me.

5. Replies: whenever you check my email, if a message is about one of my job
   applications (an interview, a rejection, an offer, a recruiter asking
   something), use the Cueversa replies skill to update my job board. Tell me
   about interviews and offers straight away. Never reply to employers for me.

6. Daily summary: every day at <TIME_E>, use the Cueversa digest skill and send
   me the summary.

7. Weekly review: every <DAY> at <TIME_F>, use the Cueversa weekly-review skill
   and send me the report.

Run each of these as its own routine, so each one does only its own job.
```

Suggested defaults to offer (the user can change them): review alerts 08:00,
find jobs 09:00 and 14:00, build CVs 10:00 and 15:00, apply 11:00 and 16:00,
summary 19:00, weekly review Sunday 17:00, in their timezone. Leave out part 1
if they have no alert channels. Fields with slow-moving postings (academia, executive, some
public sector) can drop to one search a day.

## Usage

Duet shares the user's plan limits. Briefs and check-ins count toward weekly
limits. If the user hits limits, suggest fewer runs a day rather than dropping
whole stages.
