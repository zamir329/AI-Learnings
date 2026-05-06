"""
GitHub PR MCP Server.

Exposes GitHub Pull Request tools over the MCP protocol using FastMCP.
The agent connects to this server via MCPServerStdio — it runs as a subprocess
and communicates via JSON-RPC over stdin/stdout.

Run standalone to test:
    uv run python mcp_server.py

The agent starts it automatically via MCPServerStdio when doing PR reviews.
"""
import os
import re
import base64
import requests
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv(override=True)

mcp = FastMCP("GitHub PR Tools")


# ── Helpers ───────────────────────────────────────────────────────
def _gh_headers() -> dict:
    token = os.getenv("GITHUB_TOKEN")
    h = {"Accept": "application/vnd.github.v3+json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _parse_pr_url(pr_url: str) -> tuple[str, str, int] | None:
    m = re.match(r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)", pr_url.strip())
    if not m:
        return None
    return m.group(1), m.group(2), int(m.group(3))


# ── MCP Tool 1: Fetch PR metadata ─────────────────────────────────
@mcp.tool()
def fetch_pr_info(pr_url: str) -> str:
    """Fetch metadata for a GitHub Pull Request: title, description, author,
    base/head branch, linked Jira ticket IDs, and change stats.

    Args:
        pr_url: Full GitHub PR URL e.g. https://github.com/owner/repo/pull/42
    """
    parsed = _parse_pr_url(pr_url)
    if not parsed:
        return f"Invalid PR URL: {pr_url}. Expected https://github.com/owner/repo/pull/NUMBER"
    owner, repo, pr_number = parsed
    try:
        r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
            headers=_gh_headers(), timeout=15
        )
        r.raise_for_status()
        pr = r.json()

        body = pr.get("body") or "No description"
        jira_tickets = re.findall(r"\b[A-Z][A-Z0-9]+-\d+\b", body)

        lines = [
            f"PR #{pr_number}: {pr['title']}",
            f"Author:  {pr['user']['login']}",
            f"Branch:  {pr['head']['ref']} → {pr['base']['ref']}",
            f"State:   {pr['state']}",
            f"Commits: {pr['commits']}  |  Changed files: {pr['changed_files']}",
            f"Additions: +{pr['additions']}  Deletions: -{pr['deletions']}",
        ]
        if jira_tickets:
            lines.append(f"Jira tickets referenced: {', '.join(set(jira_tickets))}")
        lines.append(f"\nDescription:\n{body[:2000]}")
        return "\n".join(lines)

    except requests.HTTPError as e:
        if e.response.status_code == 404:
            return f"PR not found: {pr_url}. Check owner/repo/number and GITHUB_TOKEN access."
        return f"GitHub API error {e.response.status_code}: {e.response.text[:300]}"
    except Exception as e:
        return f"Error fetching PR info: {e}"


# ── MCP Tool 2: List changed files ────────────────────────────────
@mcp.tool()
def list_pr_changed_files(pr_url: str) -> str:
    """List all files changed in a PR with status (added/modified/removed)
    and the diff patch for each file.

    Args:
        pr_url: Full GitHub PR URL e.g. https://github.com/owner/repo/pull/42
    """
    parsed = _parse_pr_url(pr_url)
    if not parsed:
        return f"Invalid PR URL: {pr_url}"
    owner, repo, pr_number = parsed
    try:
        r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files",
            headers=_gh_headers(), timeout=15,
            params={"per_page": 100}
        )
        r.raise_for_status()
        files = r.json()

        if not files:
            return "No files changed in this PR."

        lines = [f"Changed files in PR #{pr_number} ({len(files)} files):\n"]
        for f in files:
            status = f["status"].upper()
            additions = f.get("additions", 0)
            deletions = f.get("deletions", 0)
            lines.append(f"[{status}] {f['filename']}  (+{additions} / -{deletions})")
            patch = f.get("patch", "")
            if patch:
                patch_lines = patch.split("\n")[:40]
                lines.append("  " + "\n  ".join(patch_lines))
                if len(patch.split("\n")) > 40:
                    lines.append("  ... (truncated — use read_pr_file for full content)")
            lines.append("")
        return "\n".join(lines)
    except Exception as e:
        return f"Error listing PR files: {e}"


# ── MCP Tool 3: Read full file from PR head ───────────────────────
@mcp.tool()
def read_pr_file(pr_url: str, file_path: str) -> str:
    """Read the complete content of a file from the PR's head commit.
    Use when the diff patch is truncated or you need full context around a change.

    Args:
        pr_url: Full GitHub PR URL e.g. https://github.com/owner/repo/pull/42
        file_path: File path as shown in list_pr_changed_files e.g. src/auth/auth.service.ts
    """
    parsed = _parse_pr_url(pr_url)
    if not parsed:
        return f"Invalid PR URL: {pr_url}"
    owner, repo, pr_number = parsed
    try:
        pr_r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
            headers=_gh_headers(), timeout=15
        )
        pr_r.raise_for_status()
        head_sha = pr_r.json()["head"]["sha"]

        content_r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}",
            headers=_gh_headers(), timeout=15,
            params={"ref": head_sha}
        )
        content_r.raise_for_status()
        data = content_r.json()

        if data.get("encoding") == "base64":
            return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        return data.get("content", "Empty file")

    except requests.HTTPError as e:
        if e.response.status_code == 404:
            return f"File not found in PR head: {file_path}"
        return f"GitHub API error {e.response.status_code}: {e.response.text[:300]}"
    except Exception as e:
        return f"Error reading PR file: {e}"


# ── MCP Tool 4: Fetch PR review comments ─────────────────────────
@mcp.tool()
def fetch_pr_review_comments(pr_url: str) -> str:
    """Fetch all inline review comments on a PR (e.g. from GitHub Copilot or human reviewers).
    Returns each comment with the file path, line number, author, and comment body.

    Args:
        pr_url: Full GitHub PR URL e.g. https://github.com/owner/repo/pull/42
    """
    parsed = _parse_pr_url(pr_url)
    if not parsed:
        return f"Invalid PR URL: {pr_url}"
    owner, repo, pr_number = parsed
    try:
        r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/comments",
            headers=_gh_headers(), timeout=15,
            params={"per_page": 100}
        )
        r.raise_for_status()
        comments = r.json()

        if not comments:
            return "No review comments found on this PR."

        lines = [f"Review comments on PR #{pr_number} ({len(comments)} comments):\n"]
        for c in comments:
            author = c["user"]["login"]
            path = c["path"]
            line = c.get("line") or c.get("original_line") or "?"
            body = c["body"]
            diff_hunk = c.get("diff_hunk", "")
            lines.append(f"── [{author}] {path}  line {line} ──")
            if diff_hunk:
                # Show last 5 lines of diff hunk for context
                hunk_lines = diff_hunk.split("\n")[-5:]
                lines.append("  Context:\n  " + "\n  ".join(hunk_lines))
            lines.append(f"  Comment: {body}\n")
        return "\n".join(lines)

    except requests.HTTPError as e:
        return f"GitHub API error {e.response.status_code}: {e.response.text[:300]}"
    except Exception as e:
        return f"Error fetching review comments: {e}"


if __name__ == "__main__":
    mcp.run()
