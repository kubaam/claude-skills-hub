# Rule 06: High-Performance Scripting, Automation & Resilient Systems

## 1. Network & Automation Resilience
- **Adaptive Rate-Limiting:** For API integrations, web scrapers, and bot engines, implement token-bucket or leaky-bucket rate limiting with dynamic header inspection (`Retry-After`, `x-ratelimit-remaining`).
- **Resilient WebSockets & Streaming:**
  - Implement heartbeat/ping-pong monitoring to detect ghost disconnections.
  - Automatic reconnection logic with exponential backoff and randomized jitter to avoid the thundering herd problem.
  - Buffer unsent messages during brief reconnects when appropriate.

## 2. Headless Automation & Browser Control
- **Anti-Bot & Stealth Hygiene:**
  - Randomize viewport dimensions, user-agents, and interaction delays.
  - Avoid detectable webdriver flags (`navigator.webdriver` overrides).
  - Use deterministic element waiting strategies (`waitForSelector`, `waitForResponse`) rather than static sleeps.
- **Resource Conservation:**
  - Block unnecessary assets (images, stylesheets, fonts, analytics) when performing pure data scraping to minimize network and memory overhead.
  - Always close browser contexts and pages in `finally` blocks.

## 3. Subprocess & Background Task Management
- **Lifecycle Guarantees:**
  - Properly manage child process spawns, pipes, and signals.
  - Gracefully handle termination signals (SIGINT, SIGTERM, Windows Ctrl+C/Break) to save state and close open sockets before exit.
  - Prevent orphaned / zombie processes by attaching exit hooks and clean termination handlers.
  - On Windows, use Job Objects or `taskkill /T` to prevent orphaned child process trees when terminating parent processes.

## 4. Memory Efficiency & Streaming I/O
- **Chunked Processing:** Always stream large files and response bodies in discrete chunks rather than loading complete payloads into memory (`iter_content`, `iter_lines`, chunked file reads).
- **Connection Reuse:** Reuse HTTP client sessions and connection pools (`httpx.AsyncClient`, `requests.Session`, `aiohttp.ClientSession`) rather than instantiating new client instances per request.
- **Concurrency Throttling:** Bound async concurrency using semaphores (`asyncio.Semaphore`) or worker pools to prevent CPU, memory, and file descriptor exhaustion.
- **Subprocess Timeouts:** Always pass `timeout` to `subprocess.run` and `subprocess.Popen.communicate` to prevent indefinite hangs from child processes.
