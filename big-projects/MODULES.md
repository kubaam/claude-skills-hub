| Module | Source | Use for |
|---|---|---|
| `autoplan` | gstack | Auto-review pipeline — reads the full CEO, design, eng, and DX review skills from disk and runs them sequentially with auto-decisions using 6 decision principles. (gstack) |
| `benchmark` | gstack | Web performance regression detection. (gstack) |
| `benchmark-models` | gstack | Cross-model benchmark for gstack skills. (gstack) |
| `browse` | gstack | Drive a real browser through Aside: open a page, read it, click through a flow, take screenshots, check console errors. (gstack) |
| `canary` | gstack | Post-deploy canary monitoring. (gstack) |
| `captain` | gstack | Run a crew of coding agents from one controller (also /crew): lanes send READY blocks and never merge; the controller merges through trains, keeps the digest, relays approvals, fixes flakes daily. (gstack) |
| `careful` | gstack | Safety guardrails for destructive commands. (gstack) |
| `codex` | gstack | OpenAI Codex CLI wrapper — three modes. (gstack) |
| `context-restore` | gstack | Restore working context saved earlier by /context-save. (gstack) |
| `context-save` | gstack | Save working context. (gstack) |
| `cso` | gstack | Security audit: supported static findings; qualified profiles add reproduction and repair candidates. (gstack) |
| `design-consultation` | gstack | Design consultation: understands your product, researches the landscape, proposes a complete design system (aesthetic, typography, color, layout, spacing, motion), and generates font+color preview... (gstack) |
| `design-html` | gstack | Design finalization: generates production-quality Pretext-native HTML/CSS. (gstack) |
| `design-motion` | gstack | Design motion: animate an approved design into a seamless MP4 and GIF loop. (gstack) |
| `design-review` | gstack | Designer's eye QA: finds visual inconsistency, spacing issues, hierarchy problems, AI slop patterns, and slow interactions — then fixes them. (gstack) |
| `design-shotgun` | gstack | Design shotgun: generate multiple AI design variants, open a comparison board, collect structured feedback, and iterate. (gstack) |
| `deslop-shared-libs` | gstack | Find worthwhile shared-code extractions in recent work. (gstack) |
| `devex-review` | gstack | Live developer experience audit. (gstack) |
| `diagram` | gstack | Turn an English description (or mermaid source) into a diagram triplet: the source, an editable .excalidraw file you can open on excalidraw.com, and rendered SVG + PNG. (gstack) |
| `document-generate` | gstack | Generate missing documentation from scratch for a feature, module, or entire project. (gstack) |
| `document-release` | gstack | Release documentation audit. (gstack) |
| `eval-plan` | gstack | Preregister a paid eval (bars, arms, decoys, stop rules), dry-run it at zero cost, then run a three-item priced pilot whose spend table gates approval. (gstack) |
| `freeze` | gstack | Restrict file edits to a specific directory for the session. (gstack) |
| `gstack-upgrade` | gstack | Upgrade gstack to the latest version. |
| `guard` | gstack | Full safety mode: destructive command warnings + directory-scoped edits. (gstack) |
| `health` | gstack | Code quality dashboard. (gstack) |
| `investigate` | gstack | Systematic debugging with root cause investigation. (gstack) |
| `ios-clean` | gstack | Remove the DebugBridge SPM package and all #if DEBUG wiring from an iOS app. (gstack) |
| `ios-design-review` | gstack | Visual design audit for iOS apps on real hardware. (gstack) |
| `ios-fix` | gstack | Autonomous iOS bug fixer. (gstack) |
| `ios-qa` | gstack | Live-device iOS QA for SwiftUI apps. (gstack) |
| `ios-sync` | gstack | Regenerate the iOS debug bridge against the latest upstream gstack templates. (gstack) |
| `land-and-deploy` | gstack | Land and deploy workflow. (gstack) |
| `landing-report` | gstack | Read-only queue dashboard for workspace-aware ship. (gstack) |
| `learn` | gstack | Manage project learnings. |
| `make-pdf` | gstack | Turn any markdown file into a publication-quality PDF. (gstack) |
| `modernize` | gstack | Bring an aging pull request onto its current base and decide whether it should still exist: MODERNIZE, REWORK or CLOSE, with range-diff proof before any push. (gstack) |
| `office-hours` | gstack | YC Office Hours — two modes. (gstack) |
| `open-gstack-browser` | gstack | Launch GStack Browser — AI-controlled Chromium with the sidebar extension baked in. |
| `pair-agent` | gstack | Pair a remote AI agent with your browser. (gstack) |
| `plan-ceo-review` | gstack | CEO/founder-mode plan review. (gstack) |
| `plan-design-review` | gstack | Designer's eye plan review — interactive, like CEO and Eng review. (gstack) |
| `plan-devex-review` | gstack | Interactive developer experience plan review. (gstack) |
| `plan-eng-review` | gstack | Eng manager-mode plan review. (gstack) |
| `plan-tune` | gstack | Self-tuning question sensitivity + developer psychographic for gstack (v1: observational). (gstack) |
| `qa` | gstack | Fix browser/API/CLI/job/worker/webhook bugs. (gstack) |
| `qa-only` | gstack | Report browser/API/CLI/job/worker/webhook bugs. (gstack) |
| `retro` | gstack | Weekly engineering retrospective. (gstack) |
| `review` | gstack | Pre-landing PR review. (gstack) |
| `scrape` | gstack | Pull data from a web page through the Aside browser — your real, already signed-in sessions. (gstack) |
| `setup-browser-cookies` | gstack | Import cookies from your real Chromium browser into the headless browse session. (gstack) |
| `setup-deploy` | gstack | Configure deployment settings for /land-and-deploy. |
| `setup-gbrain` | gstack | Set up gbrain for this coding agent: install the CLI, initialize a local PGLite or Supabase brain, register MCP, capture per-remote trust policy. (gstack) |
| `ship` | gstack | Ship workflow: detect + merge base branch, run tests, review diff, bump VERSION, update CHANGELOG, commit, push, create PR. (gstack) |
| `skillify` | gstack | Codify the most recent successful /scrape flow into a permanent browser-skill on disk. (gstack) |
| `spec` | gstack | Turn vague intent into a precise, executable spec in five phases. (gstack) |
| `sync-gbrain` | gstack | Keep gbrain current with this repo's code and refresh agent search guidance in CLAUDE.md. (gstack) |
| `test-audit` | gstack | Find low-value or duplicate tests and the test-only code they keep alive. (gstack) |
| `cavecrew` | caveman | When to delegate to `cavecrew-investigator` (locate code), `cavecrew-builder` (1-2 file edit) or `cavecrew-reviewer` (diff review) instead of working inline or using `Explore`. Their output is compressed, so main context |
| `caveman` | caveman | Terse caveman voice: answer first, fluff gone, every technical fact kept. Use for /caveman, "caveman mode", "talk like caveman", "be brief", "less tokens". Stays on until "stop caveman" or "normal mode". |
| `caveman-commit` | caveman | Write a Conventional Commits message compressed to intent only. Use for "write a commit", "commit message", /commit or /caveman-commit. |
| `caveman-compress` | caveman | Compress a memory file such as CLAUDE.md or a todo list into caveman format to save input tokens, keeping a readable backup. Sends the file's text to the configured model provider. Trigger: /caveman-compress. |
| `caveman-discover` | caveman | Find and label every LLM workflow in the repository so Caveman Cloud groups spend by workflow instead of one bucket. Use for "discover workflows" or breaking LLM spend down by workflow. |
| `caveman-evidence-review` | caveman | Read-only review of Caveman Cloud evidence: cost, Cave Score, workflows, traces, latency, errors, routing, savings. Use when asked what Caveman found or where LLM spend goes. |
| `caveman-explore` | caveman | Read-only repository explorer for cold-start orientation, broad cross-file localization, or when a direct search failed. Skip it when the exact file or symbol is already named. Returns path:line citations only; its reads |
| `caveman-help` | caveman | Quick-reference card for the three caveman skills and their commands. Trigger: /caveman-help or "caveman help". |
| `caveman-learn` | caveman | Act on a Caveman learn report - review the ranked token sinks, apply cost-lowering fixes with per-edit consent, and report what those fixes returned. Use when asked to lower an agent's token cost, what caveman has saved, |
| `caveman-manage` | caveman | Inspect Caveman Cloud's experiment lifecycle and block unsafe execution. Use when asked to start, approve, cancel, promote or roll back a Caveman experiment. |
| `caveman-optimize` | caveman | Turn a Caveman optimization observation into an operator-chosen candidate with a paired baseline evaluation. Use when asked to inspect or evaluate a Caveman optimization report. Needs explicit approval. |
| `caveman-review` | caveman | Compressed code review - one line per finding with location, problem and fix. Use for /caveman-review, "review this PR", or "review the diff". |
| `caveman-setup` | caveman | Wire a repository through the Caveman Cloud gateway so every LLM request is measured, with no behavior change. Use for "set up caveman" or adding LLM spend observability. |
| `caveman-stats` | caveman | Show recorded output and cache-read token usage and mode attribution for the current Claude Code session, or locate the host's native usage report. Trigger: /caveman-stats. |
| `investigate-first` | caveman | Diagnose ambiguous failures before editing. Use for unknown causes, intermittent behavior, performance regressions, or investigations needing evidence-ranked hypotheses. |
| `lean-build` | caveman | Build feature work with high overbuilding risk. Use for new behavior, product slices, or integrations where repository reuse, strict scope, and an explicit stop condition matter. |
| `megacave` | caveman | Caveman in Classical Chinese: 文言文 register, far fewer characters, technical terms verbatim. Invoke only with /megacave or /caveman wenyan. Stays on until "stop caveman" or "normal mode". |
| `migration` | caveman | Implement reversible compatibility-safe transitions. Use for schema, data, API, protocol, configuration, or dependency migrations requiring rollback and preservation proof. |
| `safe-refactor` | caveman | Restructure code while preserving behavior. Use for extraction, consolidation, ownership moves, or cleanup where verification must bracket structural edits. |
| `surgical-patch` | caveman | Fix bugs and small behavior changes at the narrowest responsible layer. Use when regression proof, preserved surrounding behavior, and task-relevant tests matter. |
| `ultracave` | caveman | Caveman at maximum compression: fragments, one word when one word is enough, each fact once. Invoke only with /ultracave or /caveman ultra. Stays on until "stop caveman" or "normal mode". |
| `verify-and-stop` | caveman | Prove existing work meets acceptance conditions without expanding scope. Use for validation-only tasks, completion checks, focused gate runs, and last-mile proof. |
| `bmad` | BMAD-METHOD | Answers BMad questions and recommends the next skill from what is installed. Use when the user asks bmad for help, what to do next or where to start; to set up, update, repair, doctor, migrate or check the status of the  |
| `bmad-advanced-elicitation` | BMAD-METHOD | Push the LLM to reconsider, refine, and improve its recent output. Use when user asks for deeper critique or mentions a known deeper critique method, e.g. socratic, first principles, pre-mortem, red team |
| `bmad-agent-analyst` | BMAD-METHOD | Business analyst for market research, competitive analysis, and requirements. Use when the user asks to talk to Mary or requests the business analyst |
| `bmad-agent-architect` | BMAD-METHOD | System architect and technical design leader. Use when the user asks to talk to Winston or requests the architect |
| `bmad-agent-dev` | BMAD-METHOD | Senior software engineer who implements stories and code changes. Use when the user asks to talk to Amelia or requests the developer agent |
| `bmad-agent-pm` | BMAD-METHOD | Product manager for PRD creation and requirements discovery. Use when the user asks to talk to John or requests the product manager |
| `bmad-agent-po` | BMAD-METHOD | Sofia, the Product Owner: turns any input (an idea, brief, PRD, transcript, notes) into a ticket''s requirements, slices initiatives into epics and epics into stories, writes and refines tickets, runs the board, validate |
| `bmad-agent-ux-designer` | BMAD-METHOD | UX designer and UI specialist. Use when the user asks to talk to Sally or requests the UX designer |
| `bmad-architecture` | BMAD-METHOD | Work out and record the architecture decisions that keep separately built parts of a system consistent, in a short architecture document. Creates, updates, or validates one; works from a ticket file, with an existing cod |
| `bmad-brainstorming` | BMAD-METHOD | Facilitate a brainstorming session using diverse creative techniques. Use when the user says 'help me brainstorm' or 'help me ideate |
| `bmad-build` | BMAD-METHOD | Turns implementation work into working code, reviewed and verified. Use when the user delegates a feature, story, bug fix, or meaningful change; a bare story or issue link counts. Skip obvious, low-risk mechanical mainte |
| `bmad-build-auto` | BMAD-METHOD | One iteration of an unattended development loop. Use when invoked by name |
| `bmad-code-review` | BMAD-METHOD | Review code changes with several independent reviewers in parallel, then triage and present the findings. Use when the user says "run code review" or "review this code |
| `bmad-customize` | BMAD-METHOD | Authors and updates customization overrides for installed BMad skills. Use when the user says 'customize bmad', 'override a skill', 'change agent behavior', or 'customize a workflow |
| `bmad-deep-recon` | BMAD-METHOD | Decision-grade research on a topic or this repository. Use when the user says "deep recon", "research this", "draft a research prompt", "process this research report", "market research", "domain research", "technical res |
| `bmad-eval` | BMAD-METHOD | Runs the evals of a BMad skill through the agent harness the user works in and reports what they show: baseline against the bare model, variant against a stripped or prior version, quality against a rubric, and trigger a |
| `bmad-forge-idea` | BMAD-METHOD | Test a half-formed idea in a questioning conversation, with different personas probing its weak points, until the user can act on it or drop it with confidence. Optionally writes a short brief for planning skills to buil |
| `bmad-party-mode` | BMAD-METHOD | Orchestrates lively group discussions between installed BMAD agents or custom personas, and helps author custom parties. Use when the user requests party mode, a roundtable, or multiple agent perspectives — or wants to c |
| `bmad-prd` | BMAD-METHOD | Create, update, or validate a PRD. Use when the user wants help producing, editing, or validating a PRD |
| `bmad-prfaq` | BMAD-METHOD | Test a product concept with Amazon's Working Backwards method: write the press release for the finished product first, then answer hard customer and stakeholder questions, ending in a complete PRFAQ document. Use when th |
| `bmad-product-brief` | BMAD-METHOD | Create, update, or validate a product brief. Use when the user wants help producing, editing, or validating a brief |
| `bmad-project-context` | BMAD-METHOD | Set up, adopt, refresh, or audit a repository''s agent instructions (the AGENTS.md block) so AI agents work well in that repo. Also records observed agent mistakes as pitfalls. Use when invoked by name |
| `bmad-qa-generate-e2e-tests` | BMAD-METHOD | Add end-to-end and API tests for features that already work, following the project''s existing test harness. Use when the user asks for e2e tests, API tests, or automated coverage of an existing feature, or says "create  |
| `bmad-retrospective` | BMAD-METHOD | Review a finished epic folder in the ticket tree against the evidence it left behind — the epic file, each ticket's story file and plan, diffs, commits — and produce a retrospective with sourced findings, action items, a |
| `bmad-review` | BMAD-METHOD | Runs one or more installed review lenses — adversarial critique, edge cases, verification gaps, structure, prose — and reports triaged findings. Use when, and only when, the user asks you to review a diff, a pull request |
| `bmad-toolsmith` | BMAD-METHOD | Smithy the Toolsmith builds and maintains BMad skills, agents and modules. Use when the user asks for Smithy or says "build a skill", "make an agent", "scaffold a skill", "turn my session logs into a skill", "fix this sk |
| `bmad-ux` | BMAD-METHOD | Capture the user''s UX vision in two documents: DESIGN.md for how the product looks and EXPERIENCE.md for how it behaves. Use when the user says "lets create UX design" or "create UX specifications" or "help me plan the  |
| `bmad-walkthrough` | BMAD-METHOD | Guide a human review of a commit, PR, file, or directory. Use when invoked by name |
| `bmod-core-tools` | BMAD-METHOD | Required bmod metadata. Never invoke this skill. |
| `bmod-method` | BMAD-METHOD | Required bmod metadata. Never invoke this skill. |
| `bmod-toolsmith` | BMAD-METHOD | Required bmod metadata. Never invoke this skill. |
- `ralph-wiggum` — spec-driven autonomous coding loop
- `autoresearch` — metric-driven experiment loop
