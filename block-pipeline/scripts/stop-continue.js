// Stop hook: keep block-pipeline running while .claude/blocks.md has pending blocks owned by this session (Claude Code + Antigravity).
const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");

const MAX_CONTINUATIONS = 40;
const ACTIVE_LOCK_WINDOW_MS = 30 * 60 * 1000;
const RECENT_MTIME_MS = 15000;

function readStdin() {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8") || "{}");
  } catch (e) {
    if (e instanceof SyntaxError) return {};
    throw e;
  }
}

function getStateDir() {
  return process.env.BLOCK_PIPELINE_STATE_DIR || path.join(os.homedir(), ".claude", "state", "block-pipeline");
}

function extractSid(input) {
  const raw = input.session_id || input.conversationId || input.sessionId || "";
  return String(raw).replace(/[^\w-]/g, "");
}

function getStartDir(input) {
  return (
    input.cwd ||
    (Array.isArray(input.workspacePaths) && input.workspacePaths[0]) ||
    process.cwd()
  );
}

function canonicalKey(filePath) {
  let resolved = path.resolve(filePath);
  try {
    resolved = fs.realpathSync.native(resolved);
  } catch {
    // Keep path.resolve result if file doesn't exist or realpath fails
  }
  const normalized = resolved.replace(/\\/g, "/");
  return process.platform === "win32" ? normalized.toLowerCase() : normalized;
}

function ownerFilePath(blocksPath) {
  const hash = crypto.createHash("sha256").update(canonicalKey(blocksPath)).digest("hex").slice(0, 16);
  return path.join(getStateDir(), `owner-${hash}.json`);
}

function isBlocksMdPath(filePath) {
  if (!filePath) return false;
  const norm = String(filePath).replace(/\\/g, "/");
  const lower = process.platform === "win32" ? norm.toLowerCase() : norm;
  return lower.endsWith("/.claude/blocks.md");
}

function writeOwner(blocksPath, sid) {
  const stateDir = getStateDir();
  fs.mkdirSync(stateDir, { recursive: true });
  const target = ownerFilePath(blocksPath);
  const tmp = `${target}.tmp-${process.pid}-${Date.now()}`;
  const payload = {
    blocksPath: canonicalKey(blocksPath),
    sid,
    updatedAt: Date.now(),
  };
  fs.writeFileSync(tmp, JSON.stringify(payload, null, 2));
  fs.renameSync(tmp, target);
}

function readOwner(blocksPath) {
  try {
    const target = ownerFilePath(blocksPath);
    if (!fs.existsSync(target)) return null;
    return JSON.parse(fs.readFileSync(target, "utf8"));
  } catch {
    return null;
  }
}

function parseExplicitOwner(text) {
  const m = String(text || "").match(/<!--\s*owner\s*:\s*([^\s>]+)\s*-->/i);
  if (!m) return null;
  const val = m[1];
  if (val.toLowerCase() === "any") return "any";
  return val.replace(/[^\w-]/g, "");
}

function isInfiniteLoop(text) {
  return /<!--\s*loop\s*:\s*infinite\s*-->/i.test(String(text || ""));
}

function looksLikeWriteCommand(cmd) {
  const s = String(cmd || "");
  if (!/blocks\.md/i.test(s)) return false;

  // Check for write/redirect patterns
  const hasWriteSyntax = /(>>?|\bSet-Content\b|\bOut-File\b|\bAdd-Content\b|\btee\s+|\bpython[w3]?\s+|\bnode\s+|\bsed\s+-i|\bcp\s+|\bmv\s+|\bCopy-Item\b|\bMove-Item\b)/i.test(s);
  if (!hasWriteSyntax) return false;

  // Exclude pure read-only inspection patterns if no actual redirect operator exists
  const isReadOnly = /^\s*(Get-Content|Get-Item|Select-String|git\s+(status|log|diff|show)|cat|type|head|tail|more|less)\b/i.test(s);
  if (isReadOnly && !/>/.test(s)) return false;

  return true;
}

function findBlocksFile(start) {
  let dir = path.resolve(start);
  for (;;) {
    const f = path.join(dir, ".claude", "blocks.md");
    if (fs.existsSync(f)) return f;
    if (fs.existsSync(path.join(dir, ".git"))) return null;
    const up = path.dirname(dir);
    if (up === dir) return null;
    dir = up;
  }
}

function handleClaim(input) {
  const sid = extractSid(input);
  if (!sid) return;

  const startDir = getStartDir(input);
  const rawPath =
    input.tool_input?.file_path ||
    input.tool_input?.path ||
    input.toolCall?.args?.Path ||
    input.toolCall?.args?.TargetFile ||
    input.toolCall?.args?.file_path ||
    input.toolCall?.args?.path ||
    "";

  if (rawPath) {
    const resolved = path.isAbsolute(rawPath) ? rawPath : path.resolve(startDir, rawPath);
    if (!isBlocksMdPath(resolved)) return;
    if (fs.existsSync(resolved)) {
      writeOwner(resolved, sid);
    }
    return;
  }

  const rawCmd = String(input.tool_input?.command || input.toolCall?.args?.CommandLine || "");
  if (rawCmd && /blocks\.md/i.test(rawCmd) && looksLikeWriteCommand(rawCmd)) {
    const blocks = findBlocksFile(startDir);
    if (!blocks) return;
    try {
      const stat = fs.statSync(blocks);
      if (Date.now() - stat.mtimeMs > RECENT_MTIME_MS) return;
    } catch {
      return;
    }

    const owner = readOwner(blocks);
    if (owner && owner.sid !== sid && Date.now() - (owner.updatedAt || 0) < ACTIVE_LOCK_WINDOW_MS) {
      return; // Do not steal from another active owner
    }
    writeOwner(blocks, sid);
  }
}

function handleStop(input) {
  const isAntigravity =
    process.argv.includes("--antigravity") ||
    "continuationActive" in input ||
    "terminationReason" in input ||
    ("conversationId" in input && !("session_id" in input));

  // In Antigravity, never loop on errors, cancellations, or budget/invocation caps.
  if (isAntigravity && input.terminationReason && input.terminationReason !== "NO_TOOL_CALL") {
    return;
  }

  const startDir = getStartDir(input);
  const blocks = findBlocksFile(startDir);
  if (!blocks) return;

  let text;
  try {
    text = fs.readFileSync(blocks, "utf8");
  } catch {
    return;
  }

  if (/^- \[!\]/m.test(text)) return;
  const infinite = isInfiniteLoop(text);
  const next = text.split(/\r?\n/).find((l) => l.startsWith("- [ ]"));
  if (!next && !infinite) {
    try {
      fs.unlinkSync(ownerFilePath(blocks));
    } catch {
      // best effort cleanup
    }
    return;
  }

  const sid = extractSid(input);
  if (!sid) return;

  const explicit = parseExplicitOwner(text);
  if (explicit) {
    if (explicit !== "any" && explicit !== sid) return;
  } else {
    const owner = readOwner(blocks);
    if (!owner || owner.sid !== sid) return;
  }

  const stateDir = getStateDir();
  fs.mkdirSync(stateDir, { recursive: true });
  const counter = path.join(stateDir, `${sid}.count`);
  const n = fs.existsSync(counter) ? Number(fs.readFileSync(counter, "utf8")) || 0 : 0;
  if (!infinite && n >= MAX_CONTINUATIONS) return;

  fs.writeFileSync(counter, String(n + 1));
  let reason;
  if (next) {
    reason = infinite
      ? `block-pipeline (infinite evolution mode, cycle ${n + 1}): next pending block in ${blocks}: "${next.slice(6)}". Execute it with REAL code/content/feature git diff changes (not read-only audit theater), run scoped tests + full-cycle verification, commit, safe_push, mark [x], and append the next concrete block (- [ ] ...).`
      : `block-pipeline: next pending block in ${blocks}: "${next.slice(6)}". Run it per the block-pipeline skill (in this thread: test, commit, mark [x]). Continuation ${n + 1}/${MAX_CONTINUATIONS}.`;
  } else {
    reason = `block-pipeline (infinite evolution mode, cycle ${n + 1}): all previous blocks in ${blocks} are [x]. Do NOT stop with a status table — invent and append a NEW concrete feature/fix/content/PC-tool improvement block (- [ ] ...) into ${blocks}, ship real git diff changes, verify, commit, and safe_push.`;
  }
  process.stdout.write(
    JSON.stringify({
      decision: isAntigravity ? "continue" : "block",
      reason,
    })
  );
}

function main() {
  const input = readStdin();
  if (process.argv.includes("--claim")) {
    handleClaim(input);
  } else {
    handleStop(input);
  }
}

main();
