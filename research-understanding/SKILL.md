---
name: research-understanding
description: Understand and explain any codebase or diff, onboard, research what people said in the last 30 days, job search with tailored CV. Auto-use for repo comprehension, code explanation, recent trends, job applications. Read SKILL.md table.
---

# research-understanding

One best module per job. Read `modules/<module>/SKILL.md`. Use alternates only when the best pick does not fit.

| Job | Best pick | Alternates |
|---|---|---|
| Understand a codebase | `understand` | understand-onboard, understand-explain, understand-domain |
| Explain a diff/PR | `understand-diff` |  |
| Map a repo to save tokens, architecture/path questions | top-level `graphify` skill (`graphify-out/` present -> query it first) | `understand` |
| Read PDF/DOCX/PPTX/XLSX/HTML/EPUB/audio | `markitdown` |  |
| Recent opinions / trends (30 days) | `last30days` | agent-reach skill for platform reading |
| Jobs + CV | `career-ops` |  |


All other modules (full list with sources): `MODULES.md`. Auto-applies; never wait for a slash command — module docs that mention `/command` mean: run that module's workflow directly.
