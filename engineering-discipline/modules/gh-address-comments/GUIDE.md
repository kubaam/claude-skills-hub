---
name: gh-address-comments
description: Address review and issue comments on the open GitHub PR for the current branch using gh CLI. Use when user says "address PR comments", "fix review feedback", "respond to PR review", or "handle PR comments". Verifies gh auth first and prompts to authenticate if not logged in. Do NOT use for creating PRs, CI debugging (use gh-fix-ci), or general Git operations.
metadata:
  author: github.com/openai/skills
  version: '1.0.0'
  short-description: Address comments in a GitHub PR review
---

# PR Comment Handler

Guide to find the open PR for the current branch and address its comments with gh CLI.

**Prerequisites:** Ensure `gh` is authenticated before running commands. Check authentication status with `gh auth status`. If not authenticated, instruct the user to run `gh auth login` to authenticate with GitHub.

## 1) Inspect comments needing attention

The upstream helper script (github.com/openai/skills) is not vendored here; use the commands below.

```bash
gh pr view --json number,url
gh api "repos/{owner}/{repo}/pulls/<n>/comments" --paginate    # inline review comments
gh api "repos/{owner}/{repo}/pulls/<n>/reviews" --paginate     # review summaries
gh api "repos/{owner}/{repo}/issues/<n>/comments" --paginate   # conversation comments
```

These REST calls do not report whether a thread is resolved. Check `in_reply_to_id` and the replies, or query `reviewThreads { isResolved }` through `gh api graphql`.

## 2) Ask the user for clarification

- Number all the review threads and comments and provide a short summary of what would be required to apply a fix for it
- Ask the user which numbered comments should be addressed

## 3) If user chooses comments

- Apply fixes for the selected comments

Notes:

- If gh hits auth/rate issues mid-run, prompt the user to re-authenticate with `gh auth login`, then retry.
