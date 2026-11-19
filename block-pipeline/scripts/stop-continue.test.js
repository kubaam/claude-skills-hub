const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const { spawnSync } = require("node:child_process");

const SCRIPT = path.join(__dirname, "stop-continue.js");

function makeSandbox(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "bp-test-"));
  const repoDir = path.join(root, "repo");
  const claudeDir = path.join(repoDir, ".claude");
  const stateDir = path.join(root, "state");
  fs.mkdirSync(claudeDir, { recursive: true });
  fs.mkdirSync(stateDir, { recursive: true });
  t.after(() => {
    fs.rmSync(root, { recursive: true, force: true });
  });
  return { root, repoDir, blocksPath: path.join(claudeDir, "blocks.md"), stateDir };
}

function runHook(args, payload, stateDir) {
  const res = spawnSync(process.execPath, [SCRIPT, ...args], {
    input: JSON.stringify(payload),
    encoding: "utf8",
    env: { ...process.env, BLOCK_PIPELINE_STATE_DIR: stateDir },
    windowsHide: true,
  });
  assert.equal(res.status, 0, `Hook exited with ${res.status}: ${res.stderr}`);
  const out = (res.stdout || "").trim();
  return out ? JSON.parse(out) : null;
}

function listOwnerFiles(stateDir) {
  return fs.readdirSync(stateDir).filter((n) => n.startsWith("owner-") && n.endsWith(".json"));
}

test("1. Unowned blocks.md does not block Claude Code or Antigravity Stop", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Pending task\n");

  const ccOut = runHook([], { session_id: "sess-a", cwd: repoDir }, stateDir);
  assert.equal(ccOut, null);

  const agyOut = runHook(
    ["--antigravity"],
    { conversationId: "conv-1", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
    stateDir
  );
  assert.equal(agyOut, null);
});

test("2. Session A claims via Claude Code PostToolUse -> blocks A only, not B or Antigravity C", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Task one\n");

  runHook(
    ["--claim"],
    { session_id: "sess-A", cwd: repoDir, tool_input: { file_path: ".claude/blocks.md" } },
    stateDir
  );

  const outA = runHook([], { session_id: "sess-A", cwd: repoDir }, stateDir);
  assert.equal(outA?.decision, "block");
  assert.match(outA.reason, /B1 Task one/);

  const outB = runHook([], { session_id: "sess-B", cwd: repoDir }, stateDir);
  assert.equal(outB, null);

  const outC = runHook(
    ["--antigravity"],
    { conversationId: "conv-C", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
    stateDir
  );
  assert.equal(outC, null);
});

test("3. Antigravity Session C claims via PostToolUse -> continues C, stops blocking A", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Task one\n");

  runHook(
    ["--claim"],
    { session_id: "sess-A", cwd: repoDir, tool_input: { file_path: blocksPath } },
    stateDir
  );
  // Hand off / edit by Antigravity conv-C transfers ownership
  runHook(
    ["--claim"],
    { conversationId: "conv-C", workspacePaths: [repoDir], toolCall: { args: { Path: blocksPath } } },
    stateDir
  );

  const outC = runHook(
    ["--antigravity"],
    { conversationId: "conv-C", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
    stateDir
  );
  assert.equal(outC?.decision, "continue");

  const outA = runHook([], { session_id: "sess-A", cwd: repoDir }, stateDir);
  assert.equal(outA, null);
});

test("4. Explicit owner comments (any / specific sid) override owner file", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "<!-- owner: any -->\n# Blocks\n- [ ] B1 Shared task\n");

  const outAny1 = runHook([], { session_id: "anyone-1", cwd: repoDir }, stateDir);
  const outAny2 = runHook(
    ["--antigravity"],
    { conversationId: "anyone-2", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
    stateDir
  );
  assert.equal(outAny1?.decision, "block");
  assert.equal(outAny2?.decision, "continue");

  // Claim as sess-y, but explicit comment pins to sess-x
  runHook(
    ["--claim"],
    { session_id: "sess-y", cwd: repoDir, tool_input: { file_path: blocksPath } },
    stateDir
  );
  fs.writeFileSync(blocksPath, "<!-- owner: sess-x -->\n# Blocks\n- [ ] B1 Pinned task\n");

  assert.equal(runHook([], { session_id: "sess-y", cwd: repoDir }, stateDir), null);
  assert.equal(runHook([], { session_id: "sess-x", cwd: repoDir }, stateDir)?.decision, "block");
});

test("5. Non-blocks.md edit via --claim does not create or modify owner state", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Task\n");
  const otherFile = path.join(repoDir, "README.md");
  fs.writeFileSync(otherFile, "hello\n");

  runHook(
    ["--claim"],
    { session_id: "sess-A", cwd: repoDir, tool_input: { file_path: otherFile } },
    stateDir
  );
  assert.equal(listOwnerFiles(stateDir).length, 0);
  assert.equal(runHook([], { session_id: "sess-A", cwd: repoDir }, stateDir), null);
});

test("6. Read-only run_command does not claim unowned blocks.md or steal active owner", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Task\n");

  runHook(
    ["--claim"],
    {
      conversationId: "reader-conv",
      workspacePaths: [repoDir],
      toolCall: { args: { CommandLine: "Get-Content .claude\\blocks.md" } },
    },
    stateDir
  );
  assert.equal(listOwnerFiles(stateDir).length, 0);

  // Explicit claim by sess-A, then read-only command by sess-B
  runHook(
    ["--claim"],
    { session_id: "sess-A", cwd: repoDir, tool_input: { file_path: blocksPath } },
    stateDir
  );
  runHook(
    ["--claim"],
    {
      conversationId: "reader-conv",
      workspacePaths: [repoDir],
      toolCall: { args: { CommandLine: "Select-String -Path .claude\\blocks.md -Pattern B1" } },
    },
    stateDir
  );
  assert.equal(runHook([], { session_id: "sess-A", cwd: repoDir }, stateDir)?.decision, "block");
  assert.equal(
    runHook(
      ["--antigravity"],
      { conversationId: "reader-conv", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
      stateDir
    ),
    null
  );
});

test("7. Completed [x] clears owner file; failed [!] never blocks even for owner", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Task\n");

  runHook(
    ["--claim"],
    { session_id: "sess-A", cwd: repoDir, tool_input: { file_path: blocksPath } },
    stateDir
  );
  assert.equal(listOwnerFiles(stateDir).length, 1);

  // Failed block [!] -> never blocks
  fs.writeFileSync(blocksPath, "# Blocks\n- [!] B1 Failed\n- [ ] B2 Next\n");
  assert.equal(runHook([], { session_id: "sess-A", cwd: repoDir }, stateDir), null);
  assert.equal(listOwnerFiles(stateDir).length, 1);

  // All completed [x] -> never blocks and cleans up owner file
  fs.writeFileSync(blocksPath, "# Blocks\n- [x] B1 Done\n- [x] B2 Done\n");
  assert.equal(runHook([], { session_id: "sess-A", cwd: repoDir }, stateDir), null);
  assert.equal(listOwnerFiles(stateDir).length, 0);
});

test("8. Antigravity non-NO_TOOL_CALL terminationReason never continues even for owner", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "# Blocks\n- [ ] B1 Task\n");

  runHook(
    ["--claim"],
    { conversationId: "conv-C", workspacePaths: [repoDir], toolCall: { args: { Path: blocksPath } } },
    stateDir
  );

  for (const reason of ["ERROR", "CANCELLED", "MAX_INVOCATIONS"]) {
    const out = runHook(
      ["--antigravity"],
      { conversationId: "conv-C", workspacePaths: [repoDir], terminationReason: reason },
      stateDir
    );
    assert.equal(out, null, `Expected null for terminationReason=${reason}`);
  }
});

test("9. <!-- loop: infinite --> bypasses MAX_CONTINUATIONS (40) for owner while blocking non-owners", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "<!-- loop: infinite -->\n# Blocks\n- [ ] B1 Evolve factory\n");

  runHook(
    ["--claim"],
    { session_id: "sess-inf", cwd: repoDir, tool_input: { file_path: blocksPath } },
    stateDir
  );
  // Pre-seed counter past MAX_CONTINUATIONS = 40
  fs.writeFileSync(path.join(stateDir, "sess-inf.count"), "45");

  const outOwner = runHook([], { session_id: "sess-inf", cwd: repoDir }, stateDir);
  assert.equal(outOwner?.decision, "block");
  assert.match(outOwner.reason, /infinite evolution mode, cycle 46/);
  assert.match(outOwner.reason, /B1 Evolve factory/);
  assert.equal(fs.readFileSync(path.join(stateDir, "sess-inf.count"), "utf8"), "46");

  // Non-owner in the same repo must still NOT be blocked
  assert.equal(runHook([], { session_id: "sess-other", cwd: repoDir }, stateDir), null);
  assert.equal(
    runHook(
      ["--antigravity"],
      { conversationId: "agy-other", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
      stateDir
    ),
    null
  );
});

test("10. <!-- loop: infinite --> continues when all blocks [x] while [! ] still stops cleanly", (t) => {
  const { repoDir, blocksPath, stateDir } = makeSandbox(t);
  fs.writeFileSync(blocksPath, "<!-- loop: infinite -->\n# Blocks\n- [x] B1 Done\n- [x] B2 Done\n");

  runHook(
    ["--claim"],
    { conversationId: "conv-inf", workspacePaths: [repoDir], toolCall: { args: { Path: blocksPath } } },
    stateDir
  );
  assert.equal(listOwnerFiles(stateDir).length, 1);

  const outAgy = runHook(
    ["--antigravity"],
    { conversationId: "conv-inf", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
    stateDir
  );
  assert.equal(outAgy?.decision, "continue");
  assert.match(outAgy.reason, /all previous blocks in .* are \[x\]/);
  assert.match(outAgy.reason, /invent and append a NEW concrete/);
  assert.equal(listOwnerFiles(stateDir).length, 1);

  // Failed block [!] must STILL stop cleanly even in infinite mode
  fs.writeFileSync(blocksPath, "<!-- loop: infinite -->\n# Blocks\n- [x] B1 Done\n- [!] B2 Failed\n");
  assert.equal(
    runHook(
      ["--antigravity"],
      { conversationId: "conv-inf", workspacePaths: [repoDir], terminationReason: "NO_TOOL_CALL" },
      stateDir
    ),
    null
  );
});

