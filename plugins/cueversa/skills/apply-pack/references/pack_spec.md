# Pack specification

What a finished pack contains and the standard each file is held to. Same depth
in bulk and direct mode. A pack the user has to rework before sending has not
saved them anything.

## Folder

`Career/NNN_Company_Role/` under the Drive `packs/` folder, using the next free
NNN. Derive it from the board, the largest number in existing `Folder` values,
plus one, compared with the largest NNN already in the packs folder itself; never a stored counter. Company is the **end client** where known; for
agency listings with a hidden client, use the agency name and record the
hidden-client fact in the role brief.

## Files

| File | Contents |
| --- | --- |
| `jd.txt` | The spec verbatim, plus source URL, recruiter, date received, and the verification line (date checked, posting age, applicant count, open/closed) |
| `<candidate>-<company>-cv.md` | The tailored CV, canonical, written to the CV writing standard from `cv-copy.md` |
| `<candidate>-<company>-cv.txt` / `.docx` / `.pdf` | Rendered from the `.md` by `scripts/render_cv.py`, one consistent template |
| `requirements.json` | The JD's requirements, tiered, each mapped to a verbatim CV snippet or marked an honest gap |
| `sources.json` | Every CV bullet with the evidence-bank ids it was written from |
| `ATS_Report.txt` | `cv_quality.py` report (coverage gate, formatting, keywords, was/now rewrite audit), integrity notes, human fit assessment |
| `Reply_Email_<Company>_<Recruiter>.md` | Ready-to-send reply plus a "Before you send" checklist. Only when there is a named recruiter or agency approach |
| `Role_Brief.md` | The main working document (structure below) |
| `pack.json` | `{ "notion_page_id", "role_id", "nnn", "company", "role", "lane", "fit_score", "supported_coverage" }`, binding folder to card to Supabase role |

## Tailoring the CV

Follow `../../../shared/cv-writing-standard.md` in full. In short: pick one
lane, select, rewrite and reorder from the evidence bank, never invent, and
prove every bullet with `sources.json`.

1. Load `cv-copy.md`, `cv-lanes.md`, `cv_rules.json` and the answer bank from
   Drive (pipeline-rules section 1).
2. Extract the JD's requirements into `requirements.json` (tiered; logistics such
   as location or clearance tagged `logistics`).
3. Pick the lane on how the job operates. Use that lane's headline and summary.
4. Select and order bullets by relevance to the essential requirements within
   the bullet budget; rewrite wording where it helps, keeping every fact and
   number from the cited ids. Write `sources.json` as you go.
5. Build the skills section from evidenced items only, ordered by relevance.
6. Render: `python3 scripts/render_cv.py <stem>.md` (txt, docx, pdf).
7. Gate: `python3 scripts/cv_quality.py --cv <stem>.md --jd jd.txt
   --requirements requirements.json --sources sources.json --bank cv-copy.md
   --rules cv_rules.json --lanes cv-lanes.md --lane <LANE> --report ATS_Report.txt`.
   Iterate the CV, never the scorer, until PASS.
8. Upload every file to the Drive pack folder. If the PDF upload fails, re-render
   with `--core-fonts` and retry once. No PDF in Drive means the pack is not
   complete and the role is not promoted.

`scripts/ats_weighted.py` is kept for a quick keyword view; it never gates.

**New facts reconcile back.** If the user confirms a real skill or result the
bank lacks, add it to `master-cv.json` and `cv-copy.md` through
`cueversa:setup` before using it. Never add it from a JD.

## Role brief structure

1. **Snapshot table**, title, client, supplier, recruiter, location, duration,
   type, rate or band, right to work, CV coverage %, Fit Score, human fit
2. **Verification line**, date checked, posting age, applicant count, any
   collision or blocking risk, with a numbered plan
3. **Requirement → evidence map**, one row per essential requirement, naming the
   specific engagement (from the master CV) that evidences it
4. **The gaps, and how to hold them**, the exact line to say out loud, plus the
   five or six specific facts to learn so the answer comes from study, not
   analogy. Naming a gap without a way to hold it just makes the user anxious
5. **Commercial notes**: rate anchor, landing and floor, contract terms (for UK
   contracts, IR35 status) or comp mechanics, supplier due diligence, what to
   confirm before signing. Flag, do not decide; tax and contract mechanics are
   general information, not advice
6. **Likely screening questions**, and where to prepare each
7. **Questions to ask them**
8. **Pack contents table**

## Research before writing the brief

Web-search and record, with URLs. Do not state a benchmark you did not look up.

- The **end client** and the **supplier**. For agency/consultancy approaches,
  check the company registry for its country (Companies House in the UK:
  incorporation date, registered address, SIC code, filing status) against the website's claims. A young or dormant-coded
  entity behind a big-sounding website is a due-diligence question about who
  contracts and pays, not an accusation
- **Comp benchmark** for that title, city and contract terms
- **Interview process**, if published
- Anything about the client's tech estate that shapes the conversation

## Same-end-client collision check

Before building, scan recent `Career/NNN_*` folders and the board for a role of
the same shape (title, city, duration, contract terms, core stack) from a
**different** agency. Agencies push the same end-client requirement, and a
duplicate submission usually kills the candidate at both. Do this even when the
client is not named. If found, say so loudly in the brief and put a
right-to-represent question in the recruiter reply.

## Writing style

Plain, human, direct. Short sentences. No filler. No em dashes. The recruiter
reply has to read like the user wrote it, not a template, it is the first
writing sample the recruiter sees.
