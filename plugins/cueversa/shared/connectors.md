# Cueversa connectors: what each app is for

Cueversa runs on the user's own accounts. Nothing is hosted by Cueversa. Every
skill checks this table in its preflight and degrades the way the last column
says instead of failing outright.

| App | Need | What Cueversa uses it for | If it is missing |
|---|---|---|---|
| **Notion** | Required | The Job Pipeline board (one card per role), saved views, the optional activity log | Stop. Nothing works without the board. Ask the user to connect Notion. |
| **Google Drive** | Required | Config, master CV, evidence bank, answer bank, ATS registry, and every application pack (JD, tailored CV, PDF, report). Drive is the durable home: the cloud sandbox is wiped after each session. | Stop. Ask the user to connect Google Drive. |
| **Gmail** | Strongly recommended | Reading LinkedIn job-alert emails as a source, sweeping hiring-team replies (interviews, rejections, offers), finding application confirmations, and sending the user one account-wall email from the end-of-day digest | Sourcing still runs from ATS feeds and web search. The replies sweep and alert ingestion are skipped and the report says so. |
| **Supabase** | Strongly recommended | The dedupe and claim layer: one row per requisition so no role is carded or applied to twice, plus run logs and reconciliation reports | Dedupe falls back to the Notion board using `scripts/dedupe_key.py`. That is slower and weaker on reposts; the report says "dedupe: Notion fallback". |
| **Claude in Chrome** | Needed to submit, unless Claude Duet is used | Driving the user's logged-in Chrome: guest ATS forms with CV upload, LinkedIn pages that block fetches, sites WebFetch cannot read | Everything up to Ready to Apply still runs. The apply worker marks cards `Form Ready` or reports "execution pending, no browser". |
| **Claude Duet** | Optional, recommended where available | Runs Cueversa in the cloud: routines instead of computer-bound tasks, its own cloud browser for application forms, its email check-ins for replies. See `claude-duet.md` | Scheduled tasks and Claude in Chrome do the same work, with the user's computer on for forms. |
| **Web search** | Built in | Discovering new ATS boards and direct employer pages | Always available in Claude. |

Optional extras the user may already have: Google Sheets (an external leads
sheet, such as rows a research agent writes each morning), Google Calendar (not
used yet).

## How to check what is connected (silent, no narration)

1. Look at the tools present in this session. Tool names carry the app:
   `mcp__Notion__*`, `mcp__Google_Drive__*`, `mcp__Gmail__*`, `mcp__Supabase__*`,
   `mcp__claude-in-chrome__*`. Many are deferred: run ToolSearch with the app
   name (for example `+Gmail search`) before deciding an app is absent.
2. Make one cheap read call per app to confirm it actually answers (Notion
   search for "Job Pipeline", Drive search for `cueversa.config.json`, Gmail
   list labels, Supabase list projects, Chrome tabs context). A tool that is
   listed but errors on sign-in counts as "needs reconnecting", not "connected".

## How to prompt the user to connect a missing app

In an interactive run (setup, or a user-invoked skill):

1. Call `SearchMcpRegistry` with the app's name and job, for example
   `["gmail", "email"]`, `["notion"]`, `["google drive"]`, `["supabase", "postgres"]`.
2. Pass the matching `directoryUuid` values to `SuggestConnectors` so the user
   gets a one-click connect card. Suggest all missing apps in one call.
3. Say in one plain line per app what it unlocks, taken from the table above.
   Example: "Gmail lets me spot interview invites and rejections in your inbox
   and move the cards for you."
4. For filling in and submitting forms, the user needs **either Claude Duet or
   the Claude extension for Chrome**. Ask about Duet first (`claude-duet.md`). If
   they do not have Duet, tell them plainly they need the extension and walk them
   through installing it, then verify it, per setup Phase 0c. There is no
   connector card for the extension.
5. Wait for the user. When they say they have connected it, re-run the check
   from the previous section for that app only.

Never ask for passwords, API keys or tokens in chat. Supabase is connected
through its connector, not with a pasted key.

In a scheduled or unattended run, never prompt. Degrade per the table, and put
one line at the top of the report: "Not connected this run: Gmail (replies
sweep skipped)."

## Which inbox

Many users apply from one address and receive job alerts at another. The answer
bank holds both:

- `identity.application_email`: the address on every application form. Hiring
  teams reply here. This inbox carries the decisions.
- `identity.alerts_email`: where LinkedIn and job-board alerts land, if
  different.

The Gmail connector reads the account it was connected with. If that account is
not the application inbox, say so once in setup, and plan to sweep the other
inbox through Chrome by address
(`https://mail.google.com/mail/u/?authuser=<address>`, verifying the account
indicator on the page, never trusting a `/u/N` index).
