# Code Review Agent

An AI-powered code review assistant built with **PydanticAI**, **FastHTML**, and **MCP**.

It performs two layers of review:
- **Layer 1 — Requirements compliance**: checks code against a Jira ticket, PRD, and TRD
- **Layer 2 — Code quality**: flags security vulnerabilities, anti-patterns, and standards violations

It also fetches inline reviewer comments (e.g. from GitHub Copilot) and proposes fixes against your local checkout.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Browser (FastHTML + HTMX)                                  │
│  Three tabs: Code Path Review | PR Review | Fix PR Comments │
└───────────────────┬─────────────────────────────────────────┘
                    │ HTTP POST
┌───────────────────▼─────────────────────────────────────────┐
│  app.py  —  FastHTML web server (port 5050)                 │
└───────────────────┬─────────────────────────────────────────┘
                    │ async calls
┌───────────────────▼─────────────────────────────────────────┐
│  agent.py  —  PydanticAI Agent (Gemini 2.5 Flash)           │
│                                                             │
│  Local tools (9):          MCP tools (4, via subprocess):   │
│  ├─ list_directory         ├─ fetch_pr_info                 │
│  ├─ read_file              ├─ list_pr_changed_files         │
│  ├─ read_skill_file        ├─ read_pr_file                  │
│  ├─ fetch_jira_ticket      └─ fetch_pr_review_comments      │
│  ├─ read_prd                                                │
│  ├─ read_trd               mcp_server.py (FastMCP / stdio)  │
│  ├─ search_past_reviews ←── ChromaDB + SentenceTransformer  │
│  ├─ replace_in_file (gated)                                 │
│  └─ run_linter                                              │
│                                                             │
│  Structured output: CodeReview (Pydantic model)             │
└─────────────────────────────────────────────────────────────┘
```

**Concepts demonstrated:**
- Tool calling & multi-tool chaining (PydanticAI)
- Structured outputs (Pydantic models)
- RAG pipeline (ChromaDB + SentenceTransformer)
- Skills / markdown memory (knowledge_base/)
- MCP (Model Context Protocol) via FastMCP over stdio
- LLM-as-a-Judge evaluation (evaluator.py)
- FastHTML + HTMX for reactive UI
- Responsible AI: gated file edits, confidence flags, honest scoring

---

## Project Structure

```
code-review-agent/
├── agent.py              # PydanticAI agent, tools, run_review / run_pr_review / run_pr_fix
├── app.py                # FastHTML web UI (3 tabs)
├── mcp_server.py         # FastMCP server — GitHub PR tools over MCP protocol
├── ingest.py             # RAG ingestion: indexes past reviews into ChromaDB
├── evaluator.py          # LLM-as-a-Judge harness with 5 test cases
├── .env.example          # Required environment variables
├── pyproject.toml        # UV project config and dependencies
│
├── knowledge_base/       # Skill files — loaded on demand by the agent
│   ├── table_of_contents.md
│   ├── python_standards.md
│   ├── typescript_nestjs_standards.md
│   ├── security_checklist.md
│   ├── review_guidelines.md
│   └── common_antipatterns.md
│
├── sample_project/       # Intentionally flawed code for testing
│   ├── prd.md
│   ├── trd.md
│   └── src/
│       ├── auth.py       # SQL injection, MD5, hardcoded secret
│       └── models.py     # Weak validation, ambiguous fields
│
└── requirements_store/
    ├── reviews/          # Add past review .md files here, then run ingest.py
    └── index/            # ChromaDB vector index (auto-created)
```

---

## Setup

### 1. Prerequisites

- Python 3.11+
- [UV](https://docs.astral.sh/uv/) package manager

```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Clone and install

```bash
cd code-review-agent
uv sync
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

| Variable | Required | Description |
|---|---|---|
| `GOOGLE_API_KEY` | Yes | Google AI Studio API key (for Gemini 2.5 Flash) |
| `GITHUB_TOKEN` | For PR reviews | GitHub Personal Access Token (repo read scope) |
| `JIRA_URL` | For Jira features | e.g. `https://your-org.atlassian.net` |
| `JIRA_EMAIL` | For Jira features | Your Atlassian account email |
| `JIRA_API_TOKEN` | For Jira features | Jira API token |
| `SAMPLE_TICKET` | Optional | Ticket ID to use when running `agent.py` directly |

Get a Google API key at [aistudio.google.com](https://aistudio.google.com).

### 4. Index past reviews (RAG)

```bash
uv run python ingest.py
```

This creates a sample review automatically if `requirements_store/reviews/` is empty.
Add your own past review `.md` files there and re-run to improve search quality.

---

## Running

### Web UI

```bash
uv run python app.py
```

Open [http://localhost:5050](http://localhost:5050)

**Tab 1 — Code Path Review:**
- Enter a local directory path (e.g. `/Users/you/project/src`)
- Optionally add a Jira ticket ID, PRD path, and TRD path
- The agent reads all files, checks requirements, and returns a scored review

**Tab 2 — Pull Request Review:**
- Paste a GitHub PR URL (e.g. `https://github.com/owner/repo/pull/42`)
- Optionally add PRD / TRD paths for requirements tracing
- The agent fetches PR metadata, all changed files and diffs, and reviews them

**Tab 3 — Fix PR Comments:**
- Paste a GitHub PR URL + the path to your local checkout of the PR branch
- The agent fetches all inline review comments (Copilot, humans), reads your local files, and proposes or applies fixes

### CLI (quick test against sample project)

```bash
uv run python agent.py
```

Runs a review against `sample_project/src` using `sample_project/prd.md` and `sample_project/trd.md`.

### MCP server (standalone test)

```bash
uv run python mcp_server.py
```

Starts the FastMCP server over stdio. The agent starts it automatically as a subprocess — you only need this for debugging.

---

## Evaluation

Run the LLM-as-a-Judge harness to measure review quality:

```bash
uv run python evaluator.py
```

Runs 5 test cases (SQL injection, hardcoded secrets, MD5, false positive check, missing error handling) and reports accuracy. Results saved to `eval_results.json`.

Expected output:
```
[PASS] SQL injection detection
[PASS] Hardcoded secret detection
[PASS] MD5 password hashing
[PASS] False positive check — valid type hint
[PASS] Missing error handling
==================================================
Accuracy: 5/5 (100%)
```

---

## How the Review Works

The agent follows a deterministic 9-step process enforced by the system prompt:

```
1. fetch_jira_ticket()        → acceptance criteria
2. read_prd() + read_trd()    → functional and architecture requirements
3. list_directory()           → inventory of files
4. read_file() × N            → full source code
5. read_skill_file("table_of_contents.md")  → load relevant standards
6. read_skill_file(relevant)  → python/typescript/security/antipatterns
7. search_past_reviews()      → RAG lookup for similar past findings
8. run_linter()               → pyflakes syntax check
9. → CodeReview structured output
```

### Scoring

| Score | Meaning |
|---|---|
| 75–100 | Approvable as-is |
| 50–74 | Needs fixes before merge |
| 0–49 | Major issues, do not merge |

### Severity levels

| Level | When used |
|---|---|
| `critical` | Security vulnerabilities, data loss risk |
| `major` | Missing requirements, broken logic |
| `minor` | Standards violations, maintainability |
| `suggestion` | Improvements, not blocking |

---

## Adding Knowledge

### Add a new coding standard

Create `knowledge_base/your_language_standards.md` and add an entry to `knowledge_base/table_of_contents.md`.

### Add past reviews to RAG

Drop `.md` or `.txt` files into `requirements_store/reviews/` then run `uv run python ingest.py`.

### Change the LLM

Edit the model string in `agent.py`:

```python
agent = Agent(
    "google-gla:gemini-2.5-flash",   # change this
    ...
)
```

PydanticAI supports `openai:gpt-4o`, `anthropic:claude-sonnet-4-6`, and others.

---

## Responsible AI Design

- `replace_in_file()` is explicitly documented as **only callable after user approval** — the system prompt forbids autonomous use
- Ambiguous requirements are marked `unclear` rather than guessed
- A score above 75 has a defined meaning: approvable as-is — the agent cannot inflate scores
- The agent states confidence when uncertain (`"if you are unsure about a finding, say so"`)
- Logfire traces every LLM call, tool invocation, and token for full observability
