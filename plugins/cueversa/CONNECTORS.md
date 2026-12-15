# Connectors

Cueversa runs entirely on your own accounts. `cueversa:setup` checks each one
and shows you a connect card for anything missing. Full detail, including how
each skill behaves without an app, is in `shared/connectors.md`.

| App | Need | Used for |
|---|---|---|
| Notion | Required | Your Job Pipeline board |
| Google Drive | Required | Config, CV, evidence bank, answer bank, ATS registry, every application pack |
| Gmail | Recommended | Job-alert emails, hiring-team replies, confirmation emails, your end-of-day account-wall email |
| Supabase | Recommended | Never applying to the same job twice; run logs and reconciliation |
| Claude in Chrome | Needed to submit | Filling and submitting guest ATS forms with your CV; LinkedIn |

No passwords, API keys or tokens are ever asked for in chat. Cueversa never
creates accounts on job sites; roles behind a signup wall are collected and sent
to you so you can register in one sitting.
