#!/usr/bin/env node
/**
 * Shared Antigravity lifecycle hook adapter for the Claude Code token stack.
 * Zero duplicated business logic: delegates directly to caveman, context-mode,
 * context-optimizer (read-cache), serena-hooks, social_reach, freellmapi-watchdog,
 * code-review-graph, project_sync, maintenance, and block-pipeline.
 *
 * Fail-open everywhere: hook errors never block the user's agent loop.
 */
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { execFileSync, spawn } from "node:child_process";

const require = createRequire(import.meta.url);
const HOME = os.homedir();
const CLAUDE_DIR = path.join(HOME, ".claude");
const STATE_DIR = path.join(CLAUDE_DIR, "state", "agy-turns");
const LOCAL_BIN = path.join(HOME, ".local", "bin");

const cmpVer = (a, b) =>
  a.split(".").map(Number).reduce((r, x, i) => r || x - (Number(b.split(".")[i]) || 0), 0);

function newestCacheDir(relBase) {
  const base = path.join(CLAUDE_DIR, "plugins", "cache", relBase);
  if (!fs.existsSync(base)) return null;
  const dirs = fs.readdirSync(base).filter((v) => /^\d/.test(v)).sort(cmpVer);
  return dirs.length ? path.join(base, dirs[dirs.length - 1]) : null;
}

function readStdin() {
  try {
    const raw = fs.readFileSync(0, "utf8").replace(/^\uFEFF/, "");
    return raw.trim() ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function getCwd(payload) {
  if (typeof payload.cwd === "string" && payload.cwd && fs.existsSync(payload.cwd)) {
    return payload.cwd;
  }
  if (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) {
    return payload.workspacePaths[0];
  }
  return process.cwd();
}

function getSid(payload) {
  const raw = payload.conversationId || payload.sessionId || "default";
  return "agy-" + String(raw).replace(/[^\w-]/g, "_");
}

function spawnDetached(cmd, args, cwd) {
  try {
    const child = spawn(cmd, args, {
      cwd: cwd && fs.existsSync(cwd) ? cwd : HOME,
      detached: true,
      stdio: "ignore",
      windowsHide: true,
    });
    child.unref();
  } catch {
    // non-fatal background helper
  }
}

function runSync(cmd, args, stdinObj, timeoutMs = 4000, cwd = HOME) {
  try {
    const out = execFileSync(cmd, args, {
      input: stdinObj === undefined ? undefined : JSON.stringify(stdinObj),
      encoding: "utf8",
      timeout: timeoutMs,
      cwd: cwd && fs.existsSync(cwd) ? cwd : HOME,
      stdio: ["pipe", "pipe", "ignore"],
      windowsHide: true,
    });
    return (out || "").trim();
  } catch {
    return "";
  }
}

function parseJsonSafe(raw) {
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function runContextMode(eventPayload, cwd, timeoutMs = 4000) {
  const cmDir = newestCacheDir("context-mode/context-mode");
  if (!cmDir) return null;
  const hookMjs = path.join(cmDir, "hook.mjs");
  if (!fs.existsSync(hookMjs)) return null;
  const raw = runSync(process.execPath, [hookMjs, "--agent", "gemini"], eventPayload, timeoutMs, cwd);
  return parseJsonSafe(raw);
}

function cleanCtxPrefix(text) {
  return String(text || "").replace(/mcp_context-mode_/g, "");
}

function isInternalStatePath(filePath) {
  if (!filePath) return false;
  const norm = filePath.replace(/\\/g, "/").toLowerCase();
  return (
    norm.includes("/.gemini/antigravity/brain/") ||
    norm.endsWith("/.claude/blocks.md") ||
    norm.includes("/.claude/state/")
  );
}

function loadCavemanModules() {
  const dir = newestCacheDir("caveman/caveman");
  if (!dir) return null;
  const hooksDir = path.join(dir, "src", "hooks");
  try {
    return {
      hooksDir,
      config: require(path.join(hooksDir, "caveman-config.js")),
    };
  } catch {
    return null;
  }
}

function buildCavemanText(cm, mode) {
  if (!cm || !mode || mode === "off" || mode === "manual") return "";
  const { config, hooksDir } = cm;
  if (["commit", "review", "compress"].includes(mode)) {
    return `CAVEMAN MODE ACTIVE — mode: ${mode}. Follow /caveman-${mode}.`;
  }
  const body = config.loadRuleset ? config.loadRuleset(mode, hooksDir) : null;
  const banner = config.rulesetBanner ? config.rulesetBanner(mode) : `CAVEMAN MODE ACTIVE — mode: ${mode}`;
  const rules = body ? body.trimEnd() : (config.fallbackRuleset ? config.fallbackRuleset(mode, hooksDir) : "");
  return `${banner}\n\n${rules}\n\nPonytail discipline: smallest complete diff, reuse existing helpers, verify before reporting.`;
}

function normalizeReadArgs(args = {}) {
  const filePath = args.Path || args.AbsolutePath || args.file_path || args.path || "";
  const start =
    typeof args.StartLine === "number" ? Math.max(0, args.StartLine - 1) : args.offset;
  const end =
    typeof args.EndLine === "number" ? Math.max(0, args.EndLine - 1) : undefined;
  let limit = typeof args.limit === "number" ? args.limit : undefined;
  if (typeof start === "number" && typeof end === "number" && end >= start) {
    limit = end - start + 1;
  }
  return { filePath, offset: start, limit };
}

function isCodeFile(filePath) {
  if (!filePath) return false;
  return /\.(py|ts|tsx|js|jsx|mjs|cjs|rs|go|cs|cpp|cc|c|h|hpp|java|kt|rb|php|lua|swift)$/i.test(filePath);
}

// ── Event handlers ────────────────────────────────────────────────────────────

async function onSessionStart(payload) {
  const cwd = getCwd(payload);
  const sid = getSid(payload);

  // Non-blocking background maintenance & indexers
  spawnDetached(process.execPath, [path.join(CLAUDE_DIR, "hooks", "freellmapi-watchdog.js")], cwd);
  const bashExe = "C:/Program Files/Git/bin/bash.exe";
  if (fs.existsSync(bashExe)) {
    spawnDetached(bashExe, [path.join(CLAUDE_DIR, "hooks", "maintenance.sh")], cwd);
  }
  const pySync = path.join(CLAUDE_DIR, "tools", "project_sync.py");
  if (fs.existsSync(pySync)) {
    spawnDetached("pythonw", [pySync, "--apply", "--quiet"], cwd);
  }
  const crgExe = path.join(LOCAL_BIN, "code-review-graph.exe");
  if (fs.existsSync(crgExe) && fs.existsSync(path.join(cwd, ".git"))) {
    spawnDetached(crgExe, ["build"], cwd);
  }

  // Skip SessionStart injectSteps (Caveman/context-mode/Serena systemMessage):
  // Antigravity Orchestrator (Argon / MODEL_PLACEHOLDER_M668) stalls on "Working"
  // when SessionStart injects a systemMessage step before the first model turn.
  // Explicit /caveman commands in onPreInvocation still work on demand.
  return {};
}

async function onPreInvocation(payload) {
  const cwd = getCwd(payload);
  const sid = getSid(payload);
  const prompt = String(payload.lastUserInput || "").trim();
  if (!prompt) return {};

  // Deduplicate: run once per user turn, not on every tool-result model call
  fs.mkdirSync(STATE_DIR, { recursive: true });
  const turnFile = path.join(STATE_DIR, `${sid}.json`);
  const turnKey = `${payload.initialNumSteps ?? ""}:${prompt}`;
  try {
    const prev = JSON.parse(fs.readFileSync(turnFile, "utf8"));
    if (prev.turnKey === turnKey) return {};
  } catch {
    // first time seeing this turn
  }
  try {
    fs.writeFileSync(turnFile, JSON.stringify({ turnKey, at: Date.now() }));
  } catch {
    // ignore
  }

  const messages = [];

  // Handle caveman mode toggles
  const lower = prompt.toLowerCase().replace(/[.!?\s]+$/, "");
  const cm = loadCavemanModules();
  if (cm) {
    try {
      if (lower === "stop caveman" || lower === "normal mode" || lower === "/caveman off") {
        cm.config.writeSessionMode(CLAUDE_DIR, sid, null);
        messages.push("CAVEMAN MODE OFF — normal prose resumed.");
      } else {
        const m = lower.match(/^\/(caveman|ultracave|megacave)(?:\s+(lite|full|ultra|wenyan|caveman|ultracave|megacave))?$/);
        if (m) {
          const requested = m[2] || m[1];
          const canonical = cm.config.canonicalMode ? (cm.config.canonicalMode(requested) || requested) : requested;
          cm.config.writeSessionMode(CLAUDE_DIR, sid, canonical);
          const txt = buildCavemanText(cm, canonical);
          if (txt) messages.push(txt);
        }
      }
    } catch {
      // non-fatal
    }
  }

  // Prefetch social/video URLs via shared social_reach.py (uses agent-reach + FreeLLMAPI)
  const hasSocialUrl = /https?:\/\/(?:www\.|m\.|mobile\.)?(?:x\.com|twitter\.com|fxtwitter\.com|vxtwitter\.com|reddit\.com|redd\.it|instagram\.com|facebook\.com|fb\.watch|youtube\.com|youtu\.be|tiktok\.com|vm\.tiktok\.com|threads\.net|threads\.com|linkedin\.com|bilibili\.com|b23\.tv|xiaohongshu\.com|xhslink\.com|v2ex\.com)\b/i.test(prompt);
  if (hasSocialUrl) {
    const socialPy = path.join(CLAUDE_DIR, "hooks", "social_reach.py");
    if (fs.existsSync(socialPy)) {
      const raw = runSync("python", [socialPy], { prompt }, 60000, cwd);
      const parsed = parseJsonSafe(raw);
      const addCtx = parsed?.hookSpecificOutput?.additionalContext;
      if (addCtx) messages.push(addCtx);
    }
  }

  if (!messages.length) return {};
  return {
    injectSteps: [{ systemMessage: { systemMessage: messages.join("\n\n") } }],
  };
}

async function onPreToolUse(payload) {
  const cwd = getCwd(payload);
  const sid = getSid(payload);
  const call = payload.toolCall || {};
  const toolName = String(call.name || "");
  const args = call.args && typeof call.args === "object" ? call.args : {};

  // 1. Context-mode BeforeTool FIRST (so denied >16KB reads never poison read-cache)
  if (["run_command", "read_file", "view_file", "grep_search"].includes(toolName)) {
    let cmTool = toolName;
    let cmInput = args;
    if (toolName === "run_command") {
      cmTool = "run_shell_command";
      cmInput = { command: String(args.CommandLine || "") };
    } else if (toolName === "read_file" || toolName === "view_file") {
      const { filePath, offset, limit } = normalizeReadArgs(args);
      if (isInternalStatePath(filePath)) {
        return { decision: "allow" };
      }
      cmTool = "read_file";
      cmInput = { file_path: filePath, ...(offset !== undefined ? { offset } : {}), ...(limit !== undefined ? { limit } : {}) };
    }
    const cmRes = runContextMode(
      { hook_event_name: "BeforeTool", session_id: sid, cwd, tool_name: cmTool, tool_input: cmInput },
      cwd,
      3000
    );
    if (cmRes && cmRes.decision === "deny" && cmRes.reason && !cmRes.reason.includes("hook failed")) {
      return { decision: "deny", reason: cleanCtxPrefix(cmRes.reason) };
    }
  }

  // 2. Serena symbolic-tool reminder on consecutive code reads/greps when .serena exists
  if (["read_file", "view_file", "grep_search"].includes(toolName) && fs.existsSync(path.join(cwd, ".serena"))) {
    const serenaHooks = path.join(LOCAL_BIN, "serena-hooks.exe");
    const mappedTool = toolName === "grep_search" ? "Grep" : "Read";
    const filePath = args.Path || args.AbsolutePath || args.file_path || "";
    if (fs.existsSync(serenaHooks) && (mappedTool === "Grep" || isCodeFile(filePath))) {
      const raw = runSync(
        serenaHooks,
        ["remind", "--client", "claude-code"],
        { session_id: sid, tool_name: mappedTool, tool_input: { file_path: filePath } },
        2500,
        cwd
      );
      const parsed = parseJsonSafe(raw);
      const hs = parsed?.hookSpecificOutput;
      if (hs?.permissionDecision === "deny" && hs?.permissionDecisionReason) {
        return { decision: "deny", reason: hs.permissionDecisionReason };
      }
    }
  }

  // 3. Read-cache dedup + digest (cco) AFTER safety/size gates so only actual reads are cached
  if (toolName === "read_file" || toolName === "view_file") {
    const { filePath, offset, limit } = normalizeReadArgs(args);
    if (filePath && !isInternalStatePath(filePath)) {
      const ccoDir = newestCacheDir("cco/context-optimizer");
      if (ccoDir) {
        try {
          const { decideRead } = await import(pathToFileURL(path.join(ccoDir, "src", "read-cache.js")).href);
          const res = decideRead({
            hook_event_name: "PreToolUse",
            session_id: sid,
            cwd,
            tool_name: "Read",
            tool_input: { file_path: filePath, offset, limit },
          });
          if (res && res.deny) {
            return { decision: "deny", reason: res.deny };
          }
        } catch {
          // fail open
        }
      }
    }
  }

  return { decision: "allow" };
}

async function onPostToolUse(payload) {
  const cwd = getCwd(payload);
  const sid = getSid(payload);
  const call = payload.toolCall || {};
  const toolName = String(call.name || "");
  const args = call.args && typeof call.args === "object" ? call.args : {};

  // 1. Invalidate cco read-cache + update code-review-graph on edits
  const isEdit = [
    "edit_file",
    "write_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
  ].includes(toolName);
  if (isEdit) {
    const filePath = args.Path || args.TargetFile || args.file_path || args.path || "";
    if (filePath) {
      const ccoDir = newestCacheDir("cco/context-optimizer");
      if (ccoDir) {
        try {
          const { onFileWritten } = await import(pathToFileURL(path.join(ccoDir, "src", "read-cache.js")).href);
          onFileWritten({
            hook_event_name: "PostToolUse",
            session_id: sid,
            cwd,
            tool_name: "Edit",
            tool_input: { file_path: filePath },
          });
        } catch {
          // fail open
        }
      }
    }
    const crgExe = path.join(LOCAL_BIN, "code-review-graph.exe");
    if (fs.existsSync(crgExe) && fs.existsSync(path.join(cwd, ".code-review-graph"))) {
      spawnDetached(crgExe, ["hook-update"], cwd);
    }
    const normPath = String(filePath || "").replace(/\\/g, "/").toLowerCase();
    if (normPath.endsWith("/.claude/blocks.md")) {
      const stopScript = path.join(CLAUDE_DIR, "skills", "block-pipeline", "scripts", "stop-continue.js");
      if (fs.existsSync(stopScript)) {
        runSync(process.execPath, [stopScript, "--claim"], payload, 2000, cwd);
      }
    }
  } else if (toolName === "run_command" && /blocks\.md/i.test(String(args.CommandLine || ""))) {
    const stopScript = path.join(CLAUDE_DIR, "skills", "block-pipeline", "scripts", "stop-continue.js");
    if (fs.existsSync(stopScript)) {
      runSync(process.execPath, [stopScript, "--claim"], payload, 2000, cwd);
    }
  }

  // 2. Reset serena-hooks counter when a serena MCP tool ran
  if (/serena/i.test(toolName)) {
    const serenaHooks = path.join(LOCAL_BIN, "serena-hooks.exe");
    if (fs.existsSync(serenaHooks)) {
      runSync(serenaHooks, ["reset", "--client", "claude-code"], { session_id: sid, tool_name: toolName }, 2000, cwd);
    }
  }

  // 3. Record command/edit/error in context-mode SQLite journal for ctx_resume
  if (isEdit || ["run_command", "read_file", "view_file", "grep_search"].includes(toolName)) {
    const cmTool =
      toolName === "run_command"
        ? "run_shell_command"
        : isEdit
        ? "Edit"
        : toolName === "view_file"
        ? "read_file"
        : toolName;
    const cmInput =
      toolName === "run_command"
        ? { command: String(args.CommandLine || "") }
        : { file_path: args.Path || args.TargetFile || args.AbsolutePath || "" };
    const toolResp = payload.error ? { error: payload.error, llmContent: String(payload.error) } : { llmContent: "" };
    runContextMode(
      { hook_event_name: "AfterTool", session_id: sid, cwd, tool_name: cmTool, tool_input: cmInput, tool_response: toolResp },
      cwd,
      2500
    );
  }

  return {};
}

async function onStop(payload) {
  const cwd = getCwd(payload);
  const pySync = path.join(CLAUDE_DIR, "tools", "project_sync.py");
  if (fs.existsSync(pySync)) {
    spawnDetached("pythonw", [pySync, "--apply", "--quiet"], cwd);
  }

  const stopScript = path.join(CLAUDE_DIR, "skills", "block-pipeline", "scripts", "stop-continue.js");
  if (fs.existsSync(stopScript)) {
    const raw = runSync(process.execPath, [stopScript, "--antigravity"], payload, 4000, cwd);
    const parsed = parseJsonSafe(raw);
    if (parsed && parsed.decision === "continue") {
      return parsed;
    }
  }
  return {};
}

async function main() {
  const event = process.argv[2] || "";
  const payload = readStdin();
  let result = {};
  switch (event) {
    case "SessionStart":
      result = await onSessionStart(payload);
      break;
    case "PreInvocation":
      result = await onPreInvocation(payload);
      break;
    case "PreToolUse":
      result = await onPreToolUse(payload);
      break;
    case "PostToolUse":
      result = await onPostToolUse(payload);
      break;
    case "Stop":
      result = await onStop(payload);
      break;
    default:
      result = {};
  }
  process.stdout.write(JSON.stringify(result));
}

main().catch(() => {
  const fallback = process.argv[2] === "PreToolUse" ? { decision: "allow" } : {};
  process.stdout.write(JSON.stringify(fallback));
});
