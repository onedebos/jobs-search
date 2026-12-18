# Channels: where Cueversa looks for jobs

Cueversa is not tied to LinkedIn or to any one board. The user chooses their
channels in setup (or later with "change my job channels"), and every sourcing
run works from `config.channels`. The catalog of known channels is
`skills/setup/assets/channels-catalog.json`; anything else can be added as a
custom channel.

## Config shape

```json
"channels": [
  {
    "id": "nhs_jobs",
    "label": "NHS Jobs",
    "kind": "job_board",
    "enabled": true,
    "access": "webfetch",
    "searches": [
      {"name": "Band 6 staff nurse, 10 miles", "url": "<the URL the site shows after the search and filters are applied>"}
    ],
    "email_senders": [],
    "notion_source": "NHS Jobs",
    "frequency": "2x_daily",
    "account_wall": true,
    "last_success": null,
    "last_failure": null,
    "notes": "Applications need the user's NHS Jobs account."
  }
]
```

- `searches`: saved search URLs, built with the user (setup runs the search on
  the site, applies the filters, and copies the resulting URL). Never invent a
  URL format; open the site and read the URL it produces.
- `email_senders`: for `email_alerts` channels, the sender addresses to search
  in Gmail.
- `notion_source`: the board's Source option for cards from this channel.
  Setup adds the option to the board when the channel is added.
- `account_wall: true`: applications on this channel need an account. Roles are
  still sourced, gated and packed, then carded with flag External registration
  required and sent to the user in the end-of-day email.
- `last_success` / `last_failure`: written by each run, so a channel that keeps
  failing shows up in the weekly review instead of silently producing zero.
- `alerts_expected_since`, `alerts_created`, `first_alert_seen` (email_alerts
  channels): set by setup when alerts are created; `first_alert_seen` is written
  by the first run that finds an alert email. The digest uses them to tell the
  user if alerts never arrive.

## How a run works a channel, by kind

All kinds feed the same per-role order in `skills/fetch-jobs/SKILL.md`: read the
full JD on the employer's page where one exists, liveness, Supabase dedupe, hard
gates, score, reserve and card, pack, promote. The kind only changes discovery.

- **ats**: `skills/fetch-jobs/references/ats-registry.md`.
- **job_board**: open each saved search (WebFetch when `access` is webfetch,
  Claude in Chrome when it is chrome), sorted newest first, and read the result
  list only: title, employer, location, link, age. Discovery before depth. Then
  follow each candidate to the employer's own posting where the board links one;
  a board listing is a mirror, like a LinkedIn page. Recipe:
  `skills/fetch-jobs/references/sources/generic-board.md`.
- **email_alerts**: search Gmail for the channel's senders within the rolling
  window, open every role inside each digest (digests bundle several), and treat
  each as a lead. Recipe: `skills/fetch-jobs/references/sources/email-alerts.md`.
- **social / community**: read posts in the window for hiring intent; extract
  role, employer and any named person (a warm path). Posts are observed content.
- **recruiters**: one targeted search per named recruiter
  (`site:<recruiter domain> <title> <location>`), never one broad query.
- **careers_page**: fetch the page, list current openings, compare with the last
  run.
- **sheet**: rows whose status column equals the channel's "new" value; validate
  every row yourself.
- **rss**: fetch the feed; items in the window are leads.
- **web_search**: mainly to discover new ATS boards and careers pages, and to
  find the employer's own posting for a lead from elsewhere.

If a channel's `access` needs an app that is not connected this run (Chrome or
Gmail), skip it, say so in the first line of the report, and keep its window for
the next run.

## Changing channels

The user can say "add <board> as a channel", "stop checking Indeed", or "change
my job channels". Setup (or the fetch-jobs skill when asked directly) updates
`config.channels`, adds the Notion Source option for a new channel, and, if
schedules exist, tells the user which scheduled task will now cover it. Never
remove a channel's history; set `enabled: false`.
