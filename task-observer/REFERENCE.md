# Task Observer Reference

Detailed guidance moved from SKILL.md for token efficiency.

## Workspace Anchoring

Workspace = persistent folder anchored on ONE STABLE absolute path outside ephemeral checkouts. In Claude Code: `~/.claude/projects/<project-id>/` (NOT cwd). In Cowork: shared folder. Must survive session teardown.

Observation log directory: `[workspace]/skill-observations/observation-log/` with `archive/` subdirectory.

## Observation Log Format

Per-file observation: `NNNN-slug.md` with YAML frontmatter + Issue/Improvement/Principle body.

Required frontmatter fields:
- `id`, `title`, `status` (open/actioned/declined/superseded/parked)
- `type` (open-source/internal)
- `skill`, `proposes_skill`, `target_file` (lists, may be empty)
- `siblings_checked` (mandatory, documents sibling evaluation)
- `date`, `session_context`
- `parked_until` (mandatory when parked, empty otherwise)
- `resolved`, `resolution` (when closed)
- `reference`, `commands_verified` (context-dependent)

## ID Derivation and Archival

Before EVERY write, run the id-derivation snippet. It derives next id from max(active, archive, .id-floor)+1 AND sweeps resolved files to archive/ (status actioned/declined/superseded + resolved date < today).

Helper: `bash scripts/new-observation.sh --body <file> <slug> "[ABSOLUTE PATH]"`

Full command:
```bash
d="[ABSOLUTE PATH]/skill-observations/observation-log"
today=$(date +%F)
n_files=$(find "$d" -maxdepth 1 -name '[0-9]*.md' ! -empty | wc -l | tr -d ' ')
seen=$(cd "$d" && awk 'FNR==1 {n++; nextfile} END {print n+0}' [0-9]*.md 2>/dev/null)
[ "$n_files" -gt 0 ] && [ "${seen:-0}" -eq 0 ] && { echo "ARCHIVAL SWEEP BROKEN"; exit 1; }
( cd "$d" && LC_ALL=C awk -v today="$today" 'FNR==1 {st=""; r=""; sub(/^\357\273\277/, ""); fm=/^---[[:space:]]*$/; if (!fm) nextfile; next}
    fm && /^---[[:space:]]*$/ {if (st ~ /^(actioned|declined|superseded)$/ && r ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$/ && r < today) print FILENAME; nextfile}
    fm && /^status:/ {st=$ 2}
    fm && /^resolved:/ {r=$ 2}' [0-9]*.md 2>/dev/null | while IFS= read -r x; do mv -n "$x" archive/ 2>/dev/null; if [ -e "$x" ]; then echo "NOTE: $x not archived"; fi; done )
floor=$(sed '1!d; s/[^0-9]//g' "$d/archive/.id-floor" 2>/dev/null); floor=$((10#${floor:-0}))
ids=$(for p in "$d"/[0-9]*.md "$d"/archive/[0-9]*.md; do [ -e "$p" ] && printf '%s\n' "${p##*/}"; done | grep -oE '^[0-9]+')
[ "$(printf '%s' "$ids" | grep -c .)" -eq "$(find "$d" "$d/archive" -maxdepth 1 -name '[0-9]*.md' | wc -l)" ] || { echo "ID COMMAND BROKEN"; exit 1; }
hi=$(printf '%s\n' "$ids" | sort -n | tail -1); hi=$((10#${hi:-0}))
next_id=$(( (hi > floor ? hi : floor) + 1 ))
f="$d/$(printf '%04d' "$next_id")-<slug>.md"
[ -n "$(find "$d" -maxdepth 2 -name "$(printf '%04d' "$next_id")-*.md")" ] && { echo "COLLISION"; exit 1; }
(set -C: > "$f") || exit 1
printf '%s\n' "$next_id" > "$d/archive/.id-floor"
```

Guard: empty result over known content = broken command, not empty log.

## Sibling Check

Before writing, resolve target skill against `skill-observations/skill-families.md`. Add every applicable sibling to `skill:` list. Record verdict in `siblings_checked:` field (even if "checked, no propagation").

## Enforcement Checkpoints

Write observations without interrupting work via:
1. Mandatory 3rd-completion checkpoint: after marking 3rd, 6th, 9th todo complete, write pending observations OR append `no observations` to `checkpoints.log`.
2. Deliverable-event flush: when unit of work declared complete to human (file handed over, render, completion notification, final report).
3. Failed external write flush: on permission denial, stream closed, harness interrupt.

## Review Trigger

Read `skill-observations/last-review-date.txt`. If `never` or ≥7 days old AND open observations exist: offer review once per session. Scale offer content with backlog size (not frequency). Scheduled runs execute unprompted; interactive sessions offer only.

## Confidentiality

Type `open-source`: Principle must be fully generalized, no client names/domains/traceable details. Issue/Improvement may reference specifics for context.

Type `internal`: contains user/client/project specifics or preferences.

When uncertain, prefer `internal` and promote later.
