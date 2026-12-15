# Submit channels


> **Cueversa 2:** LinkedIn Easy Apply is used only when `apply.allow_easy_apply` is true in the config. Otherwise an Easy-Apply-only role stays at Backlog per pipeline-rules section 6. Direct email applications are valid channels: send only through a draft the user approves, or with Gmail when they have explicitly authorised it for applications.

How to route a submission and how each channel actually behaves. The routing
order is not a preference, it is a reliability ranking learned from real runs.

## Routing order

Pick the first channel that exists for the role:

1. **The company's own ATS** (Greenhouse, Ashby, Lever, Workable,
   SmartRecruiters). No account, direct file upload, free-text fields. The
   highest success rate by a wide margin.
2. **The company careers page form**, when it posts directly rather than
   redirecting.
3. **LinkedIn Easy Apply**, when no direct channel exists.
4. **A named recruiter**, as a drafted email the user sends. Never sent by this
   skill.

A LinkedIn listing that also exists on the company's ATS goes through the ATS.
Look for the company name on `job-boards.greenhouse.io`, `jobs.ashbyhq.com`,
`jobs.lever.co` before settling for Easy Apply. The `web-search` source exists
partly to do this lookup during sourcing, so a role it found usually arrives with
a channel-1 link already attached - use it rather than re-deriving one.

**A listing reached by URL is re-checked for liveness before the first form
interaction**, with `../../fetch-jobs/scripts/liveness.py`, on the page already
loaded to fill the form. Anything other than `live` stops the submission and
records `listing_closed`. Hours can pass between packing and submitting, and a
pulled ATS listing returns HTTP 200 from its board index rather than a 404, so
the page being reachable proves nothing on its own. Where a role brief already
records an apply channel ("apply via own careers site, LinkedIn responses managed
off-platform"), follow it.

## Before the final click, always

- The attached file is **this role's** CV, by exact filename. Resume pickers
  routinely pre-select the last CV used, which belongs to a different company.
- The email is the candidate's application email from the answer bank, not a
  session or workspace address, and not a platform default unless the platform
  forces it.
- Required fields are filled from the answer bank, not guessed.
- A cover letter is written only when the form requires it and `answer_selection_rules.cover_letter` allows it (pipeline-rules section 7).

## After, always

Capture confirmation: a confirmation page, an "Application sent" state, or a
confirmation email in the application-identity inbox, per
`../../fetch-jobs/references/sources/gmail-confirmations.md`. **No confirmation
means not submitted.** Record it as a blocker rather than marking the card
Applied.

Every mailbox is opened by identity (`authuser=<address>`), never by a `u/N`
index, which is a position in that browser profile rather than an account.

## Greenhouse, Ashby, Lever, Workable

The smooth path. No account required. Accepts pdf, doc, docx, txt, rtf up to a
few MB. Fields are ordinary DOM inputs that respond to normal form filling.

Upload the rendered `.pdf`. If the `.pdf` is missing or rejected, the `.docx`
from the same render is an equivalent substitute, since both come from the same
canonical `.md`. That is a format fallback, not a CV substitution, and it is
allowed. Substituting a different role's CV never is.

## Workday (`*.myworkdayjobs.com`)

**Hard stop.** Workday-hosted applications require creating an account or signing
in with Apple, Google, or email and password before the application can even be
started. There is no guest path. Account creation and password handling are
permanently prohibited.

Do not attempt a workaround. Leave the card at `Ready to Apply`, flag
`External registration required`, and report the role with its URL so the user
can create the account once, after which future roles at that employer are
reachable.

## LinkedIn Easy Apply

Works, with three known quirks. Budget two attempts, then treat as a soft block.

**The email field is a locked dropdown.** The Contact Info step offers only
addresses already linked to the LinkedIn account, with no free-text entry. If the
candidate's usual application email is not among them, use the available address
and **disclose it in the card's Notes**, naming which address went out and why.
Record the standing decision in the answer bank so the same choice is made
consistently rather than re-decided per role.

**The resume step pre-selects the wrong CV.** It defaults to the most recently
used resume, which is almost always a different company's. Read the selected
filename from the screenshot before advancing. If the correct CV is not in the
list and cannot be uploaded, that is a soft block: abandon the submission rather
than sending the wrong document.

**The modal is sometimes invisible to page-reading tools.** On some listings
`find` and `read_page` return only the background page, with the open modal
absent from the accessibility tree even at `filter: all`. Coordinate clicks on
visible elements still work, but file upload needs an element reference that
cannot be obtained, and clicking the upload button does not open a usable picker
because synthetic clicks do not carry the user-activation flag browsers require.

When the modal is unreadable and the correct CV is not already among the stored
resumes, stop after the second attempt. Close the flow cleanly by discarding the
draft application, and record `tooling_modal_unreadable` with the listing URL and
the pack folder so the user can finish it manually in under a minute.

**Keeping the stored resume list useful.** Because Easy Apply can only attach a
CV LinkedIn already holds, a successful Easy Apply submission earlier in the same
run makes that CV available later. Where several Easy Apply roles are queued,
submit through direct ATS channels first, so the LinkedIn path is attempted with
the fullest possible resume list.

## Embedded careers-page widgets

Some company careers pages render the application form inline rather than
redirecting to an ATS. Where the form lives in an iframe or shadow DOM, the
fields may accept neither coordinate clicks nor typed input, and page reads
return only top-level navigation.

Two attempts, then record `tooling_form_not_interactable` with the exact URL and
the requisition id if visible. This is not an account wall and not a CAPTCHA, so
say so explicitly in the report; the user can usually complete it manually.

## File upload constraint

The browser file-upload tool can only read files the user has shared with the
session: chat attachments, the session's uploads or outputs folder, or a
connected folder. A CV rendered anywhere else is rejected even after being sent
into the conversation.

This is why Phase 0c resolves a staging path before packing. If an upload is
rejected for path reasons mid-run, do not retry the same path twice: re-render
that CV into the staging path, try once more, then treat it as
`upload_path_rejected` and move on.

## Email to a named recruiter

Draft `Reply_Email_<Company>_<Recruiter>.md` into the pack with a "Before you
send" checklist, and surface it in the report. **Never send it.** Sending mail on
the user's behalf is outside this skill in every mode.
