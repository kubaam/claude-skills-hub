// Keep Antigravity + Claude Code + Claude Desktop MCP configs, agents, and permissions in sync.
// Silent unless something is broken or updated when invoked directly.
const fs = require("fs");
const path = require("path");
const os = require("os");

const home = os.homedir();
const slash = (p) => p.split(path.sep).join("/");
const bin = (p) => slash(path.join(home, p));
const cmp = (a, b) =>
  a.split(".").map(Number).reduce((r, x, i) => r || x - (Number(b.split(".")[i]) || 0), 0);

function newestVersionDir(dir) {
  if (!fs.existsSync(dir)) return null;
  const versions = fs.readdirSync(dir).filter((v) => /^\d/.test(v));
  return versions.sort(cmp).pop() || null;
}

function readJsonSafe(filePath, fallback = null) {
  if (!fs.existsSync(filePath)) return fallback;
  try {
    const raw = fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, "");
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function writeJsonIfChanged(filePath, obj) {
  const out = JSON.stringify(obj, null, 2) + "\n";
  const prev = fs.existsSync(filePath) ? fs.readFileSync(filePath, "utf8") : "";
  if (out !== prev) {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    fs.writeFileSync(filePath, out, "utf8");
    return true;
  }
  return false;
}

const cmVer = newestVersionDir(path.join(home, ".claude/plugins/cache/context-mode/context-mode"));
const memVer = newestVersionDir(path.join(home, ".claude/plugins/cache/thedotmack/claude-mem"));
const appData = process.env.APPDATA || path.join(home, "AppData/Roaming");
const localAppData = process.env.LOCALAPPDATA || path.join(home, "AppData/Local");

// Resolve @ooples/token-optimizer-mcp directly to node + entry JS when available.
const npmTokenOpt = path.join(appData, "npm/node_modules/@ooples/token-optimizer-mcp/dist/server/index.js");
const tokenOptimizerCfg = fs.existsSync(npmTokenOpt)
  ? { command: "node", args: [slash(npmTokenOpt)] }
  : { command: "token-optimizer-mcp", args: [] };

// Resolve chrome-devtools-mcp directly to node + entry JS when available.
const npmChromeDevtools = path.join(appData, "npm/node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js");
const chromeDevtoolsCfg = fs.existsSync(npmChromeDevtools)
  ? { command: "node", args: [slash(npmChromeDevtools)] }
  : { command: "npx", args: ["-y", "chrome-devtools-mcp@latest"] };

// Read GitHub PAT from ~/.claude/settings.json if configured.
const claudeSettingsPath = path.join(home, ".claude/settings.json");
const claudeSettings = readJsonSafe(claudeSettingsPath, {});
const ghToken = claudeSettings?.env?.GITHUB_PERSONAL_ACCESS_TOKEN || "";

// Shared MCP servers for Antigravity (~/.gemini/config/mcp_config.json)
const noterPy = bin("Desktop/chackere/!_AI/noter/.venv-yt/Scripts/python.exe");
const noterScript = bin("Desktop/chackere/!_AI/noter/noter_toolkit.py");
const noterRoot = bin("Desktop/chackere/!_AI/noter");
const noter2Bin = bin("Desktop/chackere/!_AI/nOTERINO/.venv/Scripts/noter2.exe");
const bridgeExe = "C:\\Users\\jakub\\Desktop\\New folder (2)\\antigravity-switcher.exe";

const agyBaseServers = {
  "agy-bridge": {
    command: bridgeExe,
    args: ["mcp"],
    env: { AGY_BRIDGE_ORIGIN: "antigravity" },
  },
  fetch: {
    command: bin(".local/bin/mcp-server-fetch.exe"),
    args: [],
  },
  memory: {
    command: "npx",
    args: ["-y", "@modelcontextprotocol/server-memory"],
    env: { MEMORY_FILE_PATH: bin(".mcp-memory/memory.jsonl") },
  },
  "google-cloud-pubsub": {
    authProviderType: "google_credentials",
    serverUrl: "https://pubsub.googleapis.com/mcp",
  },
  "google-compute-engine": {
    authProviderType: "google_credentials",
    serverUrl: "https://compute.googleapis.com/mcp",
  },
  "google-developer-knowledge": {
    authProviderType: "google_credentials",
    serverUrl: "https://developerknowledge.googleapis.com/mcp",
  },
  "knowledge-catalog": {
    authProviderType: "google_credentials",
    serverUrl: "https://dataplex.googleapis.com/mcp",
  },
  "vertex-ai-search": {
    authProviderType: "google_credentials",
    serverUrl: "https://discoveryengine.googleapis.com/mcp",
  },
};

if (fs.existsSync(noterPy) && fs.existsSync(noterScript)) {
  agyBaseServers.noter = {
    command: noterPy,
    args: [noterScript, "--project-root", noterRoot, "--mcp"],
    env: { PYTHONIOENCODING: "utf-8", PYTHONUNBUFFERED: "1" },
  };
}
if (fs.existsSync(noter2Bin)) {
  agyBaseServers.noter2 = {
    command: noter2Bin,
    args: ["mcp-stdio"],
    env: { PYTHONUNBUFFERED: "1", PYTHONUTF8: "1" },
  };
}

const agyServers = {
  "token-savior": {
    command: bin(".local/bin/token-savior.exe"),
    args: [],
    env: { TOKEN_SAVIOR_PROFILE: "core" },
  },
  "code-review-graph": {
    command: bin(".local/bin/code-review-graph.exe"),
    args: ["serve"],
  },
  serena: {
    command: bin(".local/bin/serena.exe"),
    args: ["start-mcp-server", "--context", "antigravity", "--project-from-cwd", "--open-web-dashboard", "false"],
  },
  headroom: {
    command: bin(".local/bin/headroom.exe"),
    args: ["mcp", "serve"],
  },
  graphify: {
    command: bin(".local/bin/graphify-mcp.exe"),
    args: [],
  },
  "token-optimizer": tokenOptimizerCfg,
  "chrome-devtools-mcp": chromeDevtoolsCfg,
  playwright: {
    command: "npx",
    args: ["-y", "@playwright/mcp@latest"],
  },
};

if (ghToken) {
  agyServers.github = {
    url: "https://api.githubcopilot.com/mcp/",
    headers: {
      Authorization: `Bearer ${ghToken}`,
    },
  };
}

if (cmVer) {
  agyServers["context-mode"] = {
    command: "node",
    args: [bin(`.claude/plugins/cache/context-mode/context-mode/${cmVer}/server.mjs`), "--agent", "gemini"],
  };
}
if (memVer) {
  const memMcp = bin(`.claude/plugins/cache/thedotmack/claude-mem/${memVer}/scripts/mcp-server.cjs`);
  if (fs.existsSync(memMcp)) {
    agyServers["claude-mem"] = { command: "node", args: [memMcp] };
  }
}

// 1. Verify uv tools + context-mode
const uvToolsRoot = path.join(appData, "uv/tools");
const uvChecks = [
  ["token-savior", ".local/bin/token-savior.exe", "token-savior-recall"],
  ["code-review-graph", ".local/bin/code-review-graph.exe", "code-review-graph"],
  ["serena", ".local/bin/serena.exe", "serena-agent"],
  ["headroom", ".local/bin/headroom.exe", "headroom-ai"],
  ["graphify", ".local/bin/graphify.exe", "graphifyy"],
  ["markitdown", ".local/bin/markitdown.exe", "markitdown"],
  ["agent-reach", ".local/bin/agent-reach.exe", "agent-reach"],
];

const missing = [];
for (const [name, exeRel, uvPkg] of uvChecks) {
  const exePath = bin(exeRel);
  const pyPath = path.join(uvToolsRoot, uvPkg, "Scripts/python.exe");
  if (!fs.existsSync(exePath) || !fs.existsSync(pyPath)) {
    missing.push(name);
  }
}
if (!cmVer) missing.push("context-mode");

// 2. Sync Antigravity ~/.gemini/config/mcp_config.json (rebuild if empty/corrupt)
const agyCfgPath = path.join(home, ".gemini/config/mcp_config.json");
const agyCfg = readJsonSafe(agyCfgPath, {}) || {};
agyCfg.mcpServers = { ...agyBaseServers, ...(agyCfg.mcpServers || {}), ...agyServers };
writeJsonIfChanged(agyCfgPath, agyCfg);

// 3. Sync Claude Code ~/.claude.json (add graphify, update chrome-devtools-mcp & headroom case)
const claudeJsonPath = path.join(home, ".claude.json");
const claudeJson = readJsonSafe(claudeJsonPath);
if (claudeJson && typeof claudeJson === "object") {
  claudeJson.mcpServers = claudeJson.mcpServers || {};
  claudeJson.mcpServers.graphify = {
    type: "stdio",
    command: bin(".local/bin/graphify-mcp.exe"),
    args: [],
    env: {},
  };
  claudeJson.mcpServers["chrome-devtools-mcp"] = {
    type: "stdio",
    ...chromeDevtoolsCfg,
    env: {},
  };
  claudeJson.mcpServers.headroom = {
    type: "stdio",
    command: bin(".local/bin/headroom.exe"),
    args: ["mcp", "serve"],
    env: {},
  };
  writeJsonIfChanged(claudeJsonPath, claudeJson);
}

// 4. Sync Claude Desktop configs with full verified MCP suite (preserving other keys)
const desktopConfigs = [
  path.join(localAppData, "Claude-Data/claude_pzs8sxrjxfjjc/claude_desktop_config.json"),
  path.join(localAppData, "Packages/Claude_pzs8sxrjxfjjc/LocalCache/Roaming/Claude/claude_desktop_config.json"),
  path.join(appData, "Claude/claude_desktop_config.json"),
];
const pyNoBytecodeEnv = { PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" };
const desktopServers = {
  "agy-bridge": {
    command: bridgeExe,
    args: ["mcp"],
    env: { AGY_BRIDGE_ORIGIN: "claude-desktop" },
  },
  "chrome-devtools-mcp": chromeDevtoolsCfg,
  "code-review-graph": {
    command: bin(".local/bin/code-review-graph.exe"),
    args: ["serve"],
    env: { ...pyNoBytecodeEnv },
  },
  fetch: {
    command: bin(".local/bin/mcp-server-fetch.exe"),
    args: [],
    env: { ...pyNoBytecodeEnv },
  },
  graphify: {
    command: bin(".local/bin/graphify-mcp.exe"),
    args: [],
    env: { ...pyNoBytecodeEnv },
  },
  headroom: {
    command: bin(".local/bin/headroom.exe"),
    args: ["mcp", "serve"],
    env: { ...pyNoBytecodeEnv },
  },
  memory: {
    command: "npx",
    args: ["-y", "@modelcontextprotocol/server-memory"],
    env: { MEMORY_FILE_PATH: bin(".mcp-memory/memory.jsonl") },
  },
  serena: {
    command: bin(".local/bin/serena.exe"),
    args: ["start-mcp-server", "--context", "desktop-app", "--open-web-dashboard", "false"],
    env: { ...pyNoBytecodeEnv },
  },
  "token-optimizer": tokenOptimizerCfg,
  "token-savior": {
    command: bin(".local/bin/token-savior.exe"),
    args: [],
    env: { TOKEN_SAVIOR_PROFILE: "core", ...pyNoBytecodeEnv },
  },
};
if (fs.existsSync(noterPy) && fs.existsSync(noterScript)) {
  desktopServers.noter = {
    command: noterPy,
    args: [noterScript, "--project-root", noterRoot, "--mcp"],
    env: { PYTHONIOENCODING: "utf-8", PYTHONUNBUFFERED: "1", ...pyNoBytecodeEnv },
  };
}
if (fs.existsSync(noter2Bin)) {
  desktopServers.noter2 = {
    command: noter2Bin,
    args: ["mcp-stdio"],
    env: { PYTHONIOENCODING: "utf-8", PYTHONUNBUFFERED: "1", ...pyNoBytecodeEnv },
  };
}
if (cmVer) {
  desktopServers["context-mode"] = {
    command: "node",
    args: [bin(`.claude/plugins/cache/context-mode/context-mode/${cmVer}/server.mjs`)],
  };
}
if (memVer) {
  const memMcp = bin(`.claude/plugins/cache/thedotmack/claude-mem/${memVer}/scripts/mcp-server.cjs`);
  if (fs.existsSync(memMcp)) {
    desktopServers["claude-mem"] = { command: "node", args: [memMcp] };
  }
}

// Clear stale MSIX AppData\Roaming\uv copy-on-write shadows that mask pyvenv.cfg inside Claude Desktop.
const msixUvShadow = path.join(localAppData, "Packages/Claude_pzs8sxrjxfjjc/LocalCache/Roaming/uv");
try {
  if (fs.existsSync(msixUvShadow) && !fs.lstatSync(msixUvShadow).isSymbolicLink()) {
    fs.rmSync(msixUvShadow, { recursive: true, force: true });
  }
} catch {
  // best-effort shadow cleanup
}

for (const dc of desktopConfigs) {
  const cfg = readJsonSafe(dc);
  if (cfg && typeof cfg === "object") {
    cfg.mcpServers = { ...(cfg.mcpServers || {}), ...desktopServers };
    writeJsonIfChanged(dc, cfg);
  }
}

// 5. Clean invalid globalPermissionGrants in ~/.gemini/config/config.json
const agyMainCfgPath = path.join(home, ".gemini/config/config.json");
const agyMainCfg = readJsonSafe(agyMainCfgPath);
if (agyMainCfg?.userSettings?.globalPermissionGrants?.allow) {
  const invalid = new Set([
    "*",
    "edit_file(*)",
    "manage_task(*)",
    "invoke_subagent(*)",
    "define_subagent(*)",
    "send_message(*)",
    "search_web(*)",
    "schedule(*)",
  ]);
  const filtered = agyMainCfg.userSettings.globalPermissionGrants.allow.filter((x) => !invalid.has(x));
  if (filtered.length !== agyMainCfg.userSettings.globalPermissionGrants.allow.length) {
    agyMainCfg.userSettings.globalPermissionGrants.allow = filtered;
    writeJsonIfChanged(agyMainCfgPath, agyMainCfg);
  }
}

// 6. Sync all ~/.claude/agents/*.md -> ~/.gemini/config/agents/*.md with Antigravity-native schema
const TOOL_MAP = {
  Read: "read_file",
  Glob: "read_file",
  Grep: "read_file",
  Edit: "edit_file",
  MultiEdit: "edit_file",
  Write: "write_file",
  Bash: ["run_command", "manage_task"],
  WebSearch: "search_web",
  WebFetch: "search_web",
};

function parseFrontmatter(text) {
  const m = text.match(/^\uFEFF?---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!m) return null;
  const fmText = m[1];
  const body = m[2];
  const fields = {};
  let currentKey = null;
  for (const rawLine of fmText.split(/\r?\n/)) {
    const listMatch = rawLine.match(/^\s+-\s+(.*)$/);
    if (listMatch && currentKey) {
      if (!Array.isArray(fields[currentKey])) fields[currentKey] = [];
      fields[currentKey].push(listMatch[1].trim().replace(/^["']|["']$/g, ""));
      continue;
    }
    const kvMatch = rawLine.match(/^([A-Za-z0-9_-]+):\s*(.*)$/);
    if (kvMatch) {
      currentKey = kvMatch[1];
      let val = kvMatch[2].trim();
      if (val.startsWith("[") && val.endsWith("]")) {
        fields[currentKey] = val
          .slice(1, -1)
          .split(",")
          .map((s) => s.trim().replace(/^["']|["']$/g, ""))
          .filter(Boolean);
      } else if (val === "") {
        fields[currentKey] = [];
      } else {
        fields[currentKey] = val.replace(/^["']|["']$/g, "");
      }
    } else {
      currentKey = null;
    }
  }
  return { fields, body };
}

function mapToolsToAgy(claudeTools, disallowedTools) {
  const disallowed = new Set(Array.isArray(disallowedTools) ? disallowedTools : []);
  const mapped = new Set(["read_file", "search_web", "call_mcp_tool"]);
  const list = Array.isArray(claudeTools) && claudeTools.length ? claudeTools : ["Read", "Edit", "Write", "Bash"];
  for (const t of list) {
    if (disallowed.has(t)) continue;
    const m = TOOL_MAP[t];
    if (Array.isArray(m)) m.forEach((x) => mapped.add(x));
    else if (m) mapped.add(m);
  }
  if (!disallowed.has("Write") && !disallowed.has("Edit") && !disallowed.has("MultiEdit")) {
    if (list.includes("Write") || list.includes("Edit")) {
      mapped.add("edit_file");
      mapped.add("write_file");
      mapped.add("run_command");
      mapped.add("manage_task");
    }
  }
  if (disallowed.has("Write")) mapped.delete("write_file");
  if (disallowed.has("Edit") || disallowed.has("MultiEdit")) mapped.delete("edit_file");
  return [...mapped];
}

function syncAntigravityAgents() {
  const claudeAgentsDir = path.join(home, ".claude/agents");
  const agyAgentsDir = path.join(home, ".gemini/config/agents");
  if (!fs.existsSync(claudeAgentsDir)) return;

  // Replace raw junction with real directory if still linked
  try {
    const st = fs.lstatSync(agyAgentsDir);
    if (st.isSymbolicLink()) {
      fs.unlinkSync(agyAgentsDir);
    }
  } catch {
    // does not exist yet
  }
  fs.mkdirSync(agyAgentsDir, { recursive: true });

  const expectedFiles = new Set();
  for (const file of fs.readdirSync(claudeAgentsDir).filter((f) => f.endsWith(".md"))) {
    const raw = fs.readFileSync(path.join(claudeAgentsDir, file), "utf8");
    const parsed = parseFrontmatter(raw);
    if (!parsed) continue;
    const { fields, body } = parsed;
    let name = String(fields.name || path.basename(file, ".md")).trim();
    if (name === "research") name = "deep-research"; // avoid built-in `research` collision
    const outFile = `${name}.md`;
    expectedFiles.add(outFile);

    const desc = String(fields.description || "").replace(/"/g, '\\"').trim();
    const agyTools = mapToolsToAgy(fields.tools, fields.disallowedTools);
    const fm = [
      "---",
      `name: ${name}`,
      `description: "${desc}"`,
      "subagent: true",
      "mainAgent: false",
      "tools:",
      ...agyTools.map((t) => `  - ${t}`),
      "---",
    ].join("\n");
    const outContent = `${fm}\n${body.replace(/^\r?\n+/, "")}`;
    const outPath = path.join(agyAgentsDir, outFile);
    const prev = fs.existsSync(outPath) ? fs.readFileSync(outPath, "utf8") : "";
    if (outContent !== prev) {
      fs.writeFileSync(outPath, outContent, "utf8");
    }
  }

  // Prune stale generated files
  for (const existing of fs.readdirSync(agyAgentsDir).filter((f) => f.endsWith(".md"))) {
    if (!expectedFiles.has(existing)) {
      fs.unlinkSync(path.join(agyAgentsDir, existing));
    }
  }
}

syncAntigravityAgents();

if (missing.length) {
  console.log(
    `token-stack: broken/missing ${missing.join(", ")} - reinstall with uv tool install --link-mode=copy`
  );
}
