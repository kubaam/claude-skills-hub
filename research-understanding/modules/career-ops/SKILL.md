---
name: career-ops
description: Job search pipeline - find and score job postings against the user's profile, tailor CV and cover letter per posting, track applications. Use for job hunting, "find me a job", CV/resume rewrite, cover letter, interview prep, offer comparison.
---

# career-ops

Rebuilt after the original upstream symlink target (`~/.agents/skills/career-ops`) was lost. Self-contained workflow; state lives in the current project under `./career/`.

## State files (create on first run)

| File | Content |
|---|---|
| `career/profile.md` | Master CV: contact, skills with evidence, every role with quantified results, education, languages, location/remote/salary constraints. Single source of truth; never invent facts. |
| `career/pipeline.md` | Table: `id \| company \| role \| url \| location \| salary \| score \| status \| next action \| date` (status: found, scored, applied, interview, offer, rejected, dropped). |
| `career/out/<id>/` | `cv.md`, `cover.md`, `notes.md` per posting. |

If `profile.md` is missing, build it from files the user gives (old CV, LinkedIn export) and ask only for missing hard facts (dates, numbers, constraints).

## 1. Find postings

- Sources: company career pages, LinkedIn Jobs, StartupJobs.cz, Jobs.cz, WeWorkRemotely, RemoteOK, HN "Who is hiring". Use web search / browser tools; for LinkedIn and gated platforms use the `agent-reach` skill (read-only).
- Capture the full posting text into `career/out/<id>/notes.md`; a URL alone rots.

## 2. Score (0-100, write breakdown to notes.md)

| Weight | Criterion |
|---|---|
| 35 | Hard-skill match: required skills present in profile with evidence |
| 20 | Seniority fit (years, scope) |
| 15 | Constraints: location/remote, language, contract type, salary floor |
| 15 | Growth/upside: stack, domain, company trajectory |
| 15 | Red flags inverted: vague role, unpaid trial, missing salary, churn signals |

Below 60 -> `dropped` with one-line reason. Hard constraint violated -> drop regardless of score.

## 3. Tailor

- `cv.md`: reorder and trim the master CV to the posting; mirror the posting's exact keywords where truthful (ATS); every bullet = action + scope + measurable result; max 2 pages; same language as the posting (CZ/EN).
- `cover.md`: max 200 words; 1) why this company specifically (a concrete fact from research), 2) two proof points mapped to their top requirements, 3) direct ask. No filler; run the `video-master-studio` humanizer module (`video-master-studio/modules/humanizer`) on the draft.
- Export on request: `pandoc cv.md -o cv.pdf` (or docx); verify the file opens and fits the page count.

## 4. Track and follow up

- Update `pipeline.md` after every action. Follow-up 7 days after applying without reply.
- Interview prep: from notes.md derive 10 likely questions (role + company specific), STAR answers from profile facts, 5 questions to ask them.
- Offers: compare in a table (gross/net CZ, benefits, remote, growth, risk); give one recommendation.

## Rules

- Never fabricate experience, titles, dates or metrics. Unknown -> ask or omit.
- Never submit an application or send a message without explicit user confirmation.
- Personal data stays local; do not send profile.md to `cheap-llm` workers.
