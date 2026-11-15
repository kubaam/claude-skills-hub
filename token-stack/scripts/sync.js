// Keep Antigravity MCP config in sync with the Claude Code token stack; silent unless something is wrong.
const fs = require("fs"), path = require("path"), os = require("os");
const home = os.homedir();
const bin = (p) => path.join(home, p).split(path.sep).join("/");
const cmDir = path.join(home, ".claude/plugins/cache/context-mode/context-mode");
const versions = fs.existsSync(cmDir) ? fs.readdirSync(cmDir).filter((v) => /^\d/.test(v)) : [];
const cmp = (a, b) => a.split(".").map(Number).reduce((r, x, i) => r || x - (Number(b.split(".")[i]) || 0), 0);
const latest = versions.sort(cmp).pop();
const servers = {
  "token-savior": { command: bin(".local/bin/token-savior.exe"), args: [], env: { TOKEN_SAVIOR_PROFILE: "core" } },
  "code-review-graph": { command: bin(".local/bin/code-review-graph.exe"), args: ["serve"] },
  serena: { command: bin(".local/bin/serena.exe"), args: ["start-mcp-server", "--context", "ide", "--project-from-cwd", "--open-web-dashboard", "false"] },
  headroom: { command: bin(".local/bin/headroom.EXE"), args: ["mcp", "serve"] },
  "token-optimizer": { command: "token-optimizer-mcp", args: [] },
};
if (latest) servers["context-mode"] = { command: "node", args: [bin(`.claude/plugins/cache/context-mode/context-mode/${latest}/server.mjs`)] };
const missing = Object.entries(servers).filter(([, s]) => s.command.includes("/") && !fs.existsSync(s.command)).map(([n]) => n);
if (!latest) missing.push("context-mode");
const cfgPath = path.join(home, ".gemini/config/mcp_config.json");
if (fs.existsSync(cfgPath)) {
  const raw = fs.readFileSync(cfgPath, "utf8");
  const cfg = JSON.parse(raw);
  cfg.mcpServers = { ...cfg.mcpServers, ...servers };
  const out = JSON.stringify(cfg, null, 2);
  if (out !== raw) fs.writeFileSync(cfgPath, out);
}
if (missing.length) console.log(`token-stack: missing ${missing.join(", ")} - reinstall per ~/.claude/skills/token-stack/SKILL.md`);
