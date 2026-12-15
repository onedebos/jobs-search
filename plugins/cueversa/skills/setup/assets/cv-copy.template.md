# Evidence bank (cv-copy.md)

Every line a tailored CV may draw on, each under its own id. Tailoring may
rewrite wording and order but every bullet in a CV must cite the ids it came
from (sources.json), and every number must appear in the cited text.

Format: an id on its own line in square brackets, a blank line, then the text on
one line. Works for any field: bullets name the actual tools, settings, clients,
patients, pupils, budgets or programmes. Ids follow the master CV: `exp-<role>-b<n>` for experience bullets,
`ev-<n>` for standalone evidence from the interview.

## Candidate

[candidate.headline]

Example Headline, Plain Words

## exp-1: Example Company, Example Title (YYYY-MM to present)

[exp-1-b1]

Built an example integration in TypeScript and NestJS that processed 1,200 partner webhooks a day with idempotency keys, cutting duplicate payouts to zero.

[exp-1-b2]

Led a team of 4 engineers through a migration from a monolith to ECS services managed in Terraform.

## Standalone evidence

[ev-1]

Ran weekly technical discovery calls with 12 enterprise customers during onboarding.

## Another field, same format

[exp-2-b1]

Coordinated care for 28 patients on an acute medical ward, leading shifts of 8 nurses and healthcare assistants.
