---
name: apply-pack
description: Build submit-ready application packs: as the CV builder routine for every job marked Apply, in bulk from the top of the pipeline, or for one role from a job link, pasted JD or card. Each pack is a numbered Career/NNN_Company_Role folder in Drive with the JD verbatim, a CV tailored from the user's evidence bank to the Cueversa CV writing standard and gated by cv_quality.py, the rendered PDF, a requirement map, a role brief and a recruiter reply when there is a named recruiter; then promotes the card to Ready to Apply when the promotion rule holds. Use when the user wants to prep, pack or tailor applications ("prep the top 5", "make a pack for this role", "tailor my CV for this job", "what should I apply to next"), or pastes a JD or recruiter email. Never submits.
---

# apply-pack: tailored, gated, complete packs

Everything the user reads (questions, updates, reports, card notes they will see) follows `../../shared/talking-to-the-user.md`: plain words, one line on what is happening and why, technical detail only under a final "Details" heading.

Read `../../shared/pipeline-rules.md`, `../../shared/cv-writing-standard.md` and
`../../shared/supabase-layer.md`. Detailed file standards:
`references/pack_spec.md`. Bulk queue selection: `references/queue_rules.md`.

## Modes

- **Direct**: a job link, pasted JD, recruiter email or a named card. If no card
  exists, run the fetch-jobs per-role order for it first (read JD, liveness,
  Supabase dedupe, hard gates, score, reserve, card, confirm). Then pack.
- **Bulk**: "prep the top N". Build the queue per `references/queue_rules.md`
  from Identified and held Backlog cards, highest Fit Score first, and pack N.
- **Build mode (the CV builder routine)**: every card with Decision `Apply`,
  no Folder, and no account-wall flag, oldest decision first, up to
  `run.packs_per_run` (default 6). Read it through the "To build" saved view.
  If the queue is longer than one run can do, say how many are left; never
  skip one silently. A card whose job is now dead gets Decision `Skip` with
  the reason.
- **Called from fetch-jobs** (only when deciding and building in one run): pack
  the role in hand, same rules.

## Per pack

1. **Re-check status and dedupe** against live state, not a snapshot. A card at
   Applied or beyond, or a Supabase match at applied or beyond, is a hard stop.
2. **Liveness** on the employer's page (`../fetch-jobs/scripts/liveness.py`).
3. **Folder**: `Career/NNN_Company_Role` under the packs folder, NNN from both
   the board and the folder (pack_spec "Folder").
4. **JD verbatim** into `jd.txt` with the verification line.
5. **CV**: follow pack_spec "Tailoring the CV" exactly. `cv_quality.py` must
   PASS. LOW FIT or an unclearable blocker: no promotion, card stays at Backlog
   with the blocker named.
6. **Render and upload** every file (`render_cv.py` needs `fpdf2` and
   `python-docx`: if an import fails, run
   `pip install --break-system-packages fpdf2 python-docx` once and retry); PDF in Drive or the pack is incomplete
   (pipeline-rules section 8).
7. **Role brief** and, when there is a named recruiter or agency approach, a
   reply email draft with a "before you send" checklist. Drafts only: never sent.
8. **Cover letter or why-company text** only when the form requires it and the
   answer bank policy allows, grounded per pipeline-rules section 7.
9. **Card**: CV Variant (PDF link), Folder, ATS Score (supported coverage %),
   Notes per pipeline-rules section 10. Verify the write.
10. **Promote** if pipeline-rules section 6 holds: Status Ready to Apply, then
    `update_status(role_id, run_id, 'ready_to_apply', 'apply_pack_promotion')`
    immediately. Otherwise leave it at Backlog with the reason.

## Report

Per pack: company, role, lane, supported coverage %, Fit Score, promoted or held
(and why), the one honest gap, Drive folder link. Then account walls, unanswered
form questions, and any pack whose PDF did not reach Drive.
