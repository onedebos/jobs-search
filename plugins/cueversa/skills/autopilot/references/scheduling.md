# The Cueversa schedule

Cueversa runs as a handful of scheduled tasks, each owning one job. Splitting the
work is deliberate: one long run that sources, packs and submits runs out of time
and drops whole sources, and a failure in one stage takes the others down with it.

**If the user has Claude Duet**, prefer it: Duet runs the same work as routines
in the cloud and fills in forms in its own browser, so nothing is tied to the
user's computer. Do not create the tasks below; give the user the filled-in
routine to paste into Duet from `../../../shared/claude-duet.md`. Create the
tasks below only for users without Duet, or for one Chrome task covering sites
that need the user's own sign-in, if they want it.

Create these with the session's scheduled-task tools (`create_trigger` or
equivalent). Never with local cron tools, which die with the session. Call them
"scheduled tasks" when talking to the user.

## The tasks

Times are suggestions in the user's `run.timezone`; write cron with
`CRON_TZ=<zone>` so daylight saving is handled. Put minutes off the hour (for
example :47 or :13) so runs are not delayed by traffic.

Every routine does one job. Searching only decides (Apply, Skip or Needs you);
the CV builder only builds; the apply routine only applies. That keeps each run
short and focused, and a slow step can never eat another step's time. The
daily summary catches anything stranded between steps.

### Standard set (`run.schedule_profile: "standard"`, recommended)

| Routine | When | Needs | Prompt core |
|---|---|---|---|
| **Cueversa: Find jobs (cloud)** | 3x daily, e.g. 08:47, 12:47, 19:47 | Notion, Drive; Gmail for alert channels; Supabase optional | Run `cueversa:fetch-jobs` over enabled channels whose access is `ats`, `webfetch`, `gmail`, `sheets` or `rss`, plus backlog arrears. Decide only: mark each job Apply, Skip or Needs you. No CVs, never apply. |
| **Cueversa: Find jobs (your browser)**, only if any `chrome` channel is enabled | 2x daily, e.g. 08:07, 14:10 | Claude extension for Chrome on the user's computer | Run `cueversa:fetch-jobs` over enabled `chrome` channels, with lane-group rotation. Decide only. |
| **Cueversa: Build CVs** | 3x daily, about an hour after each search, e.g. 09:47, 13:47, 20:47 | Notion, Drive | Run `cueversa:apply-pack` in build mode: build the tailored CV and application folder for every job marked Apply with no CV yet, run the CV check, and make it ready to apply. Never apply. |
| **Cueversa: Apply** | 4x daily, e.g. 07:15, 11:15, 15:15, 19:15 | Chrome on the user's computer, or Claude Duet | Run `cueversa:apply`: at most `apply.max_cards_per_run` jobs, one at a time. |
| **Cueversa: Replies** | 2x daily, e.g. 08:00, 16:00 | Gmail | Run `cueversa:replies`. |
| **Cueversa: Daily summary** | daily, e.g. 18:52 | Notion; Gmail for the account-wall email | Run `cueversa:digest`. |
| **Cueversa: Weekly review** | Sunday, e.g. 17:13 | Notion; Supabase optional | Run `cueversa:weekly-review`. |

### Focused set (`run.schedule_profile: "focused"`)

The search routine splits into one routine per kind of source, each with its
own times. Everything else is the same as the standard set.

| Routine | When | Prompt core |
|---|---|---|
| **Cueversa: Company job pages** | 3x daily, e.g. 09:17, 13:17, 20:17 | `cueversa:fetch-jobs` on the `ats` and `careers_page` channels, plus backlog arrears. Decide only. |
| **Cueversa: Review job alerts** | 3x daily, e.g. 07:40, 12:40, 18:40 (after alert emails usually land) | `cueversa:review-alerts`: read every alert email since the last run, open each job, mark Apply, Skip or Needs you. |
| **Cueversa: Other job boards** | 2x daily | `cueversa:fetch-jobs` on enabled `job_board`, `recruiters`, `sheet`, `rss` and `community` channels reachable without the user's browser. Decide only. |
| **Cueversa: Your-browser sites** | 2x daily | `cueversa:fetch-jobs` on enabled `chrome` channels (LinkedIn Jobs search, LinkedIn posts, sign-in boards). Decide only. Needs the user's computer. |

Space routines at least 20 minutes apart so two never work the board at once.
Without Supabase this matters more, because there is no lock between runs.

Fields with few, slow-moving postings (academia, executive search, some public
sector boards) do well with sourcing once or twice a day; fast fields (tech,
sales, hospitality) with three. Ask the user rather than assuming.

Task prompts name channel groups by access type, not by channel, so adding or
removing a channel later needs no task change: each run reads `config.channels`.

Leave out any routine whose required app is not connected, and tell the user
which and why. Apply without Chrome or Duet becomes "prepare forms only" (Form
Ready). Name routines exactly as in the tables ("Cueversa: ...") so a later
"schedule" run can find and update them instead of creating duplicates.

## Writing each task's prompt

Every firing is a fresh session with no memory. Each prompt must stand alone:

1. Who it is for and which skill to run, by name.
2. The slice it owns (sources, or "apply only"), and what it must never do
   ("never applies", "never sources").
3. "Resolve cueversa.config.json from Google Drive by exact title, newest,
   never superseded." Do not paste ids that the config already holds.
4. "Unattended run: no questions. If an app is not connected, degrade as
   shared/connectors.md says and name it in the first line of the report."
5. The report the user wants, and "end with the report as the final message so
   the notification carries it".

Keep the rules in the plugin, not the prompt. A prompt that restates the rules
drifts from them the next time the plugin is updated.

## Tasks that need the user's computer

Tasks driving Chrome must be created as requiring the user's computer. If the
computer is asleep or offline the run does not start; that is expected, not a
failure. Tell the user once: keep Chrome open with Claude in Chrome when they
want applications to go out.

## Approvals

A scheduled run stops if it hits an approval prompt. Say in one sentence which
approval setting each task got, and that turning on automatic approval in a
task's own settings is what lets it run unattended.

## Changing the schedule later

Re-run `cueversa:autopilot schedule`. It lists existing Cueversa tasks first
(names start with "Cueversa:"), updates them in place, and never creates
duplicates. Pausing or deleting tasks happens only when the user asks.
