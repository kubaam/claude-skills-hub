---
name: agy-toolkit
description: "Antigravity (agy) and Claude Code customization: agy guide, skills/rules/hooks/MCP/plugins, UI extensions and plugin navigation, scheduled automations, workflow/skill creation and testing, tweakcc, credentials, permissioned GitHub, DAK setup. Auto-use whenever configuring, debugging or extending Antigravity or Claude Code, or writing a new skill. Read SKILL.md index, then the matching module."
---

# agy-toolkit

Pick the module that matches the task and read `modules/<module>/SKILL.md` (relative to this file).

| Module | Use for |
|---|---|
| `agy-customizations` | Comprehensive guide and reference for the Antigravity Customization System. Use to explain how customizations work, their loading priority, discovery … |
| `antigravity_guide` | Provides a comprehensive guide, quick reference, and sitemap for Google Antigravity (AGY), including the Antigravity CLI (agy), Antigravity 2.0, Antig… |
| `automation` | Interactive guide to design and create a scheduled background automation. Use this skill when the user wants to create an automated or recurring sched… |
| `credentials` | Instructions for handling API keys and credentials safely, verifying their presence, and prompting the user to add them if missing using a safe protoc… |
| `dak-setup` | Configures (or reconfigures) the Google Cloud Data Agent Kit (DAK) plugin by checking gcloud and ADC credentials, collecting the GCP project ID, regio… |
| `permissioned-github` | Guidelines for interacting with GitHub and request permissions from the user when commands fail due to restrictions in the agent environment. |
| `plugin` | How to manage and create plugins — namespaced bundles of skills, agents, rules, MCP servers and hooks that install, enable and disable as a single uni… |
| `skill-designer` | Generate structured specifications, test cases, and prompts to build new skills following repository conventions. |
| `skill-idea-miner` | Extract, score, and backlog new skill ideas from assistant session interaction logs. |
| `skill-integration-tester` | Validate inter-skill handoffs, JSON schemas, workflows, and consistency across skills. |
| `tweakcc` |  |
| `ui-extension` | Build, package, run, and debug UI extensions for Antigravity: interactive web panels that render in the side pane, served by a Node.js sidecar using t… |
| `ui-plugin-navigation` | Discover UI plugin panels relevant to the current task and surface a one-click pill in chat to open (toggle) them in the side pane. Use when a running… |
| `workflow_skill_creator` | Distills a completed user workflow or interaction into a reusable agent skill. Use when the user asks to turn their workflow, interaction, or multi-st… |
