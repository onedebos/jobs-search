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

| Task | When | Needs | Prompt core |
|---|---|---|---|
| **Sourcing: cloud channels** | 3x daily, e.g. 09:47, 13:47, 20:47 | Notion, Drive; Supabase; Gmail for alert channels | Run `cueversa:fetch-jobs` over the enabled channels whose access is `ats`, `webfetch`, `gmail`, `sheets` or `rss`, plus backlog arrears. Pack and promote. Never apply. |
| **Sourcing: browser channels** (only if the user chose any `chrome` channel, such as LinkedIn Jobs, LinkedIn posts or boards that block fetches) | 2-3x daily, e.g. 08:07, 14:10, 19:07 | Claude in Chrome on the user's computer | Run `cueversa:fetch-jobs` over the enabled channels whose access is `chrome`, with lane-group rotation. Never apply. |
| **Apply** | 4x daily, e.g. 07:15, 11:15, 15:15, 19:15 | Chrome on the user's computer | Run `cueversa:apply`: at most `apply.max_cards_per_run` cards, one at a time. |
| **Replies** | 2x daily, e.g. 08:00, 16:00 | Gmail (or Chrome for a second inbox) | Run `cueversa:replies`. |
| **End-of-day digest** | daily, e.g. 18:52 | Notion; Supabase; Gmail for the account-wall email | Run `cueversa:digest`. |
| **Weekly review** | Sunday, e.g. 17:13 | Notion, Supabase; Gmail optional | Run `cueversa:weekly-review`. |

Fields with few, slow-moving postings (academia, executive search, some public
sector boards) do well with sourcing once or twice a day; fast fields (tech,
sales, hospitality) with three. Ask the user rather than assuming.

Task prompts name channel groups by access type, not by channel, so adding or
removing a channel later needs no task change: each run reads `config.channels`.

Leave out any task whose required app is not connected, and tell the user which
and why. Apply without Chrome becomes "prepare forms only" (Form Ready).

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
