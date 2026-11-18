// Stop hook: keep block-pipeline running while .claude/blocks.md has pending blocks (Claude Code + Antigravity).
const fs = require("fs");
const path = require("path");
const os = require("os");

const MAX_CONTINUATIONS = 40;

function readStdin() {
  try {
    return JSON.parse(fs.readFileSync(0, "utf8") || "{}");
  } catch (e) {
    if (e instanceof SyntaxError) return {};
    throw e;
  }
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

function main() {
  const input = readStdin();
  const isAntigravity =
    process.argv.includes("--antigravity") ||
    "continuationActive" in input ||
    "terminationReason" in input ||
    ("conversationId" in input && !("session_id" in input));

  // In Antigravity, never loop on errors, cancellations, or budget/invocation caps.
  if (isAntigravity && input.terminationReason && input.terminationReason !== "NO_TOOL_CALL") {
    return;
  }

  const startDir =
    input.cwd ||
    (Array.isArray(input.workspacePaths) && input.workspacePaths[0]) ||
    process.cwd();
  const blocks = findBlocksFile(startDir);
  if (!blocks) return;

  const text = fs.readFileSync(blocks, "utf8");
  if (/^- \[!\]/m.test(text)) return;
  const next = text.split(/\r?\n/).find((l) => l.startsWith("- [ ]"));
  if (!next) return;

  const rawSid = input.session_id || input.conversationId || "nosession";
  const sid = String(rawSid).replace(/[^\w-]/g, "");
  const stateDir = path.join(os.homedir(), ".claude", "state", "block-pipeline");
  fs.mkdirSync(stateDir, { recursive: true });
  const counter = path.join(stateDir, `${sid}.count`);
  const n = fs.existsSync(counter) ? Number(fs.readFileSync(counter, "utf8")) || 0 : 0;
  if (n >= MAX_CONTINUATIONS) return;

  fs.writeFileSync(counter, String(n + 1));
  const reason = `block-pipeline: next pending block in ${blocks}: "${next.slice(6)}". Run it per the block-pipeline skill (in this thread: test, commit, mark [x]). Continuation ${n + 1}/${MAX_CONTINUATIONS}.`;
  process.stdout.write(
    JSON.stringify({
      decision: isAntigravity ? "continue" : "block",
      reason,
    })
  );
}

main();
