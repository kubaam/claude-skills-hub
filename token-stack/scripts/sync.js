// Keep Antigravity MCP config in sync with the Claude Code token stack; silent unless something is wrong.
const fs = require("fs");
const path = require("path");
const os = require("os");

const home = os.homedir();
const bin = (p) => path.join(home, p).split(path.sep).join("/");
const cmp = (a, b) =>
  a.split(".").map(Number).reduce((r, x, i) => r || x - (Number(b.split(".")[i]) || 0), 0);

function newestVersionDir(dir) {
  if (!fs.existsSync(dir)) return null;
  const versions = fs.readdirSync(dir).filter((v) => /^\d/.test(v));
  return versions.sort(cmp).pop() || null;
}

const cmVer = newestVersionDir(path.join(home, ".claude/plugins/cache/context-mode/context-mode"));
const memVer = newestVersionDir(path.join(home, ".claude/plugins/cache/thedotmack/claude-mem"));

// Resolve @ooples/token-optimizer-mcp directly to node + entry JS when available (avoids .cmd shell hop).
const npmTokenOpt = path.join(
  process.env.APPDATA || path.join(home, "AppData/Roaming"),
  "npm/node_modules/@ooples/token-optimizer-mcp/dist/server/index.js"
);
const tokenOptimizerCfg = fs.existsSync(npmTokenOpt)
  ? { command: "node", args: [npmTokenOpt.split(path.sep).join("/")] }
  : { command: "token-optimizer-mcp", args: [] };

const servers = {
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
    args: ["start-mcp-server", "--context", "ide", "--project-from-cwd", "--open-web-dashboard", "false"],
  },
  headroom: {
    command: bin(".local/bin/headroom.EXE"),
    args: ["mcp", "serve"],
  },
  "token-optimizer": tokenOptimizerCfg,
};

if (cmVer) {
  servers["context-mode"] = {
    command: "node",
    args: [bin(`.claude/plugins/cache/context-mode/context-mode/${cmVer}/server.mjs`), "--agent", "gemini"],
  };
}
if (memVer) {
  const memMcp = bin(`.claude/plugins/cache/thedotmack/claude-mem/${memVer}/scripts/mcp-server.cjs`);
  if (fs.existsSync(memMcp)) {
    servers["claude-mem"] = { command: "node", args: [memMcp] };
  }
}

// Verify both binary trampoline AND underlying uv tool Python env (catches broken uv trampolines).
const uvToolsRoot = path.join(process.env.APPDATA || path.join(home, "AppData/Roaming"), "uv/tools");
const uvChecks = [
  ["token-savior", ".local/bin/token-savior.exe", "token-savior-recall"],
  ["code-review-graph", ".local/bin/code-review-graph.exe", "code-review-graph"],
  ["serena", ".local/bin/serena.exe", "serena-agent"],
  ["headroom", ".local/bin/headroom.EXE", "headroom-ai"],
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

const cfgPath = path.join(home, ".gemini/config/mcp_config.json");
if (fs.existsSync(cfgPath)) {
  const raw = fs.readFileSync(cfgPath, "utf8");
  const cfg = JSON.parse(raw);
  cfg.mcpServers = { ...cfg.mcpServers, ...servers };
  const out = JSON.stringify(cfg, null, 2);
  if (out !== raw) fs.writeFileSync(cfgPath, out);
}

if (missing.length) {
  console.log(
    `token-stack: broken/missing ${missing.join(", ")} - reinstall with uv tool install --link-mode=copy`
  );
}
