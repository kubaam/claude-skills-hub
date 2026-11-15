// Stop hook: keep the block pipeline running while .claude/blocks.md has pending blocks.
const fs = require("fs"), path = require("path"), os = require("os");
const MAX_CONTINUATIONS = 40;

function readStdin() {
  try { return JSON.parse(fs.readFileSync(0, "utf8") || "{}"); }
  catch (e) { if (e instanceof SyntaxError) return {}; throw e; }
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
  const blocks = findBlocksFile(input.cwd || process.cwd());
  if (!blocks) return;
  const text = fs.readFileSync(blocks, "utf8");
  if (/^- \[!\]/m.test(text)) return;
  const next = text.split(/\r?\n/).find((l) => l.startsWith("- [ ]"));
  if (!next) return;
  const sid = String(input.session_id || "nosession").replace(/[^\w-]/g, "");
  const stateDir = path.join(os.homedir(), ".claude", "state", "block-pipeline");
  fs.mkdirSync(stateDir, { recursive: true });
  const counter = path.join(stateDir, `${sid}.count`);
  const n = fs.existsSync(counter) ? Number(fs.readFileSync(counter, "utf8")) || 0 : 0;
  if (n >= MAX_CONTINUATIONS) return;
  fs.writeFileSync(counter, String(n + 1));
  process.stdout.write(JSON.stringify({
    decision: "block",
    reason: `block-pipeline: next pending block in ${blocks}: "${next.slice(6)}". Run it per the block-pipeline skill (in this thread: test, commit, mark [x]). Continuation ${n + 1}/${MAX_CONTINUATIONS}.`,
  }));
}

main();
