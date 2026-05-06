import os
import ast
import subprocess
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from jira import JIRA
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPServerStdio
import logfire
import chromadb
from sentence_transformers import SentenceTransformer

load_dotenv(override=True)

# ── Logfire ──────────────────────────────────────────────────────
logfire.configure(send_to_logfire=False)
logfire.instrument_pydantic_ai()

# ── Jira client ──────────────────────────────────────────────────
_jira_url = os.getenv("JIRA_URL", "")
if _jira_url and "your" not in _jira_url:
    try:
        jira = JIRA(
            server=_jira_url,
            basic_auth=(os.getenv("JIRA_EMAIL"), os.getenv("JIRA_API_TOKEN"))
        )
    except Exception:
        jira = None
else:
    jira = None

# ── RAG setup ────────────────────────────────────────────────────
VECTOR_STORE_PATH = Path(__file__).parent / "requirements_store" / "index"
chroma_client = chromadb.PersistentClient(path=str(VECTOR_STORE_PATH))
collection = chroma_client.get_or_create_collection("past_reviews")
embedder = SentenceTransformer("all-MiniLM-L6-v2")

# ── MCP server — GitHub PR tools ─────────────────────────────────
# Runs mcp_server.py as a subprocess and communicates via JSON-RPC over stdio.
# Only started when agent.run_mcp_servers() context is active (PR reviews only).
github_mcp = MCPServerStdio(
    "python",
    args=[str(Path(__file__).parent / "mcp_server.py")],
)

# ── Path safety ──────────────────────────────────────────────────
KNOWLEDGE_BASE = Path(__file__).parent / "knowledge_base"

def _safe_path(base: Path, user_path: str) -> Path | None:
    resolved = (base / user_path).resolve()
    if not str(resolved).startswith(str(base.resolve())):
        return None
    return resolved


# ── Structured output models ─────────────────────────────────────
class RequirementCheck(BaseModel):
    source: Literal["PRD", "TRD", "Jira"]
    requirement: str
    status: Literal["met", "partial", "missing", "unclear"]
    evidence: str
    gap: str

class ReviewComment(BaseModel):
    file: str
    line_number: int
    severity: Literal["critical", "major", "minor", "suggestion"]
    issue: str
    suggested_fix: str
    rule_reference: str

class CodeReview(BaseModel):
    overall_score: int
    summary: str
    requirements_coverage: list[RequirementCheck]
    code_comments: list[ReviewComment]
    prd_alignment_summary: str
    trd_alignment_summary: str
    all_acceptance_criteria_met: bool
    approved: bool


# ── Agent ─────────────────────────────────────────────────────────
agent = Agent(
    "google-gla:gemini-2.5-flash",
    output_type=CodeReview,
    mcp_servers=[github_mcp],
    system_prompt="""You are a senior code reviewer. You perform two layers of review:

LAYER 1 — REQUIREMENTS COMPLIANCE:
- Check every acceptance criterion from the Jira ticket: is it implemented?
- Check every functional requirement from the PRD: is it implemented?
- Check every architecture decision from the TRD: is it followed?
- Status: 'met', 'partial', 'missing', or 'unclear'
- Missing requirements are always at least 'major' severity

LAYER 2 — CODE QUALITY:
- Always start by reading knowledge_base/table_of_contents.md to know which skill files to load
- Read the relevant skill files before making quality judgments
- Search past reviews for similar patterns using search_past_reviews()
- Flag issues with exact file name, line number, and a concrete fix
- Never flag style as 'critical' — reserve critical for security and data risks

REVIEW PROCESS (always follow this order):
1. fetch_jira_ticket() — get requirements and acceptance criteria
2. read_prd() and read_trd() — get full requirement context
3. list_directory() — see what files exist
4. read_file() for each relevant file — read the implementation
5. read_skill_file("table_of_contents.md") — then load relevant skill files
6. search_past_reviews() — check for known patterns
7. Synthesize into a CodeReview structured output

RESPONSIBLE AI RULES:
- Never call replace_in_file() unless the user has explicitly approved a specific fix
- If a requirement is ambiguous, mark as 'unclear' — do not guess
- State your confidence: if you are unsure about a finding, say so in the comment
- Score honestly: a score above 75 means the code is approvable as-is"""
)


# ── Tool 1: List directory ────────────────────────────────────────
@agent.tool_plain
def list_directory(path: str) -> str:
    """List all files in a directory recursively. Use this to understand what files exist before reading them."""
    target = Path(path).resolve()
    if not target.exists():
        return f"Directory not found: {path}"
    if not target.is_dir():
        return f"Not a directory: {path}"

    lines = []
    for item in sorted(target.rglob("*")):
        if item.is_file() and not any(p.startswith(".") for p in item.parts):
            lines.append(str(item.relative_to(target)))
    return "\n".join(lines) if lines else "Empty directory"


# ── Tool 2: Read file ─────────────────────────────────────────────
@agent.tool_plain
def read_file(path: str) -> str:
    """Read the full contents of a source file. Use this to read the code being reviewed."""
    target = Path(path).resolve()
    if not target.exists():
        return f"File not found: {path}"
    if not target.is_file():
        return f"Not a file: {path}"
    try:
        return target.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {e}"


# ── Tool 3: Read skill file ───────────────────────────────────────
@agent.tool_plain
def read_skill_file(filename: str) -> str:
    """Read a file from the knowledge base (coding standards, security checklist, etc).
    Always read table_of_contents.md first to know which file to load.
    Valid filenames: table_of_contents.md, python_standards.md, security_checklist.md,
    review_guidelines.md, common_antipatterns.md"""
    safe = _safe_path(KNOWLEDGE_BASE, filename)
    if safe is None:
        return "Access denied: path outside knowledge base"
    if not safe.exists():
        return f"Skill file not found: {filename}"
    return safe.read_text(encoding="utf-8")


# ── Tool 4: Fetch Jira ticket ─────────────────────────────────────
@agent.tool_plain
def fetch_jira_ticket(ticket_id: str) -> str:
    """Fetch a Jira ticket by its ID (e.g. PROJ-123).
    Returns the title, description, and acceptance criteria."""
    if jira is None:
        return f"Jira is not configured. Set JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN in .env to enable Jira integration."
    try:
        issue = jira.issue(ticket_id, fields="summary,description,comment,issuetype,status,priority,assignee,labels")
        summary = issue.fields.summary
        description = issue.fields.description or "No description"
        status = issue.fields.status.name
        priority = getattr(issue.fields.priority, "name", "Unknown")
        assignee = getattr(issue.fields.assignee, "displayName", "Unassigned")

        lines = [
            f"Ticket: {ticket_id}",
            f"Title: {summary}",
            f"Status: {status} | Priority: {priority} | Assignee: {assignee}",
            f"\nDescription:\n{description}",
        ]

        # Extract acceptance criteria from comments or description
        if "acceptance criteria" in description.lower() or "ac:" in description.lower():
            lines.append("\n[Acceptance criteria found in description — see above]")

        return "\n".join(lines)
    except Exception as e:
        return f"Error fetching Jira ticket {ticket_id}: {e}"


# ── Tool 5: Read PRD ──────────────────────────────────────────────
@agent.tool_plain
def read_prd(path: str) -> str:
    """Read the Product Requirements Document (PRD).
    Accepts .md, .txt, .pdf, or .docx files."""
    target = Path(path).resolve()
    if not target.exists():
        return f"PRD file not found: {path}"

    suffix = target.suffix.lower()

    if suffix in [".md", ".txt"]:
        return target.read_text(encoding="utf-8")

    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(target))
            return "\n".join(page.extract_text() for page in reader.pages)
        except Exception as e:
            return f"Error reading PDF: {e}"

    if suffix == ".docx":
        try:
            from docx import Document
            doc = Document(str(target))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except Exception as e:
            return f"Error reading DOCX: {e}"

    return f"Unsupported file type: {suffix}"


# ── Tool 6: Read TRD ──────────────────────────────────────────────
@agent.tool_plain
def read_trd(path: str) -> str:
    """Read the Technical Requirements Document (TRD) or architecture doc.
    Accepts .md, .txt, .pdf, or .docx files."""
    return read_prd(path)  # Same parsing logic


# ── Tool 7: Search past reviews (RAG) ────────────────────────────
@agent.tool_plain
def search_past_reviews(query: str, n_results: int = 3) -> str:
    """Search past code reviews for similar patterns, issues, or fixes.
    Use this to find how similar problems were handled before."""
    try:
        if collection.count() == 0:
            return "No past reviews indexed yet. Run ingest.py to add past reviews."

        query_vector = embedder.encode(query).tolist()
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=min(n_results, collection.count())
        )

        if not results["documents"] or not results["documents"][0]:
            return "No similar past reviews found."

        lines = ["Similar past review findings:\n"]
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            source = meta.get("source", "unknown")
            lines.append(f"[{source}]\n{doc}\n")
        return "\n".join(lines)
    except Exception as e:
        return f"Error searching past reviews: {e}"


# ── Tool 8: Replace in file (gated) ──────────────────────────────
@agent.tool_plain
def replace_in_file(path: str, old_code: str, new_code: str) -> str:
    """Apply a fix by replacing old_code with new_code in a file.
    ONLY call this after the user has explicitly approved the specific fix in the UI.
    Never call this autonomously."""
    target = Path(path).resolve()
    if not target.exists():
        return f"File not found: {path}"
    try:
        content = target.read_text(encoding="utf-8")
        if old_code not in content:
            return f"Could not find the code to replace in {path}"
        updated = content.replace(old_code, new_code, 1)
        target.write_text(updated, encoding="utf-8")
        return f"Fix applied to {path}"
    except Exception as e:
        return f"Error applying fix: {e}"


# ── Tool 9: Run linter ────────────────────────────────────────────
@agent.tool_plain
def run_linter(path: str) -> str:
    """Run pyflakes on a Python file to detect syntax errors and undefined names.
    Returns linter output or 'No issues found'."""
    target = Path(path).resolve()
    if not target.exists():
        return f"File not found: {path}"
    if not str(target).endswith(".py"):
        return "Linter only supports .py files"
    try:
        result = subprocess.run(
            ["python", "-m", "pyflakes", str(target)],
            capture_output=True, text=True, timeout=15
        )
        output = (result.stdout + result.stderr).strip()
        return output if output else "No issues found"
    except FileNotFoundError:
        return "pyflakes not available — skipping linter check"
    except Exception as e:
        return f"Linter error: {e}"


# ── Review runner ─────────────────────────────────────────────────
async def run_review(
    code_path: str,
    ticket_id: str | None = None,
    prd_path: str | None = None,
    trd_path: str | None = None,
) -> CodeReview:
    """Run a full code review. Called by app.py."""
    parts = [f"Please review the code at: {code_path}"]

    if ticket_id:
        parts.append(f"Jira ticket: {ticket_id}")
    if prd_path:
        parts.append(f"PRD document: {prd_path}")
    if trd_path:
        parts.append(f"TRD document: {trd_path}")

    parts.append(
        "Follow the review process in your instructions: "
        "fetch the ticket, read the docs, list files, read each file, "
        "load skill files, search past reviews, then return the structured review."
    )

    prompt = "\n".join(parts)
    result = await agent.run(prompt)
    return result.output


async def run_pr_review(
    pr_url: str,
    prd_path: str | None = None,
    trd_path: str | None = None,
) -> CodeReview:
    """Run a review against a GitHub PR. Called by app.py."""
    parts = [
        f"Please review this GitHub Pull Request: {pr_url}",
        "",
        "PR REVIEW PROCESS (follow this order):",
        "1. fetch_pr_info(pr_url) — get title, description, author, linked Jira tickets",
        "2. If Jira tickets are found in the PR description, call fetch_jira_ticket() for each",
        "3. list_pr_changed_files(pr_url) — see every changed file and its diff",
        "4. read_pr_file(pr_url, file_path) for each changed file — read full content",
        "5. read_skill_file('table_of_contents.md') — then load relevant skill files",
        "6. search_past_reviews() — check for known patterns",
    ]
    if prd_path:
        parts.append(f"7. read_prd('{prd_path}') — check requirements coverage")
    if trd_path:
        parts.append(f"8. read_trd('{trd_path}') — check architecture compliance")
    parts.append("")
    parts.append(
        "For requirements_coverage: map each changed file to what PRD/TRD/Jira requirement it implements. "
        "Flag requirements that are mentioned in the PR description but not implemented in the diff."
    )

    async with agent.run_mcp_servers():
        result = await agent.run("\n".join(parts))
    return result.output


async def run_pr_fix(
    pr_url: str,
    local_code_path: str,
) -> CodeReview:
    """Fetch Copilot/reviewer comments on a PR and apply fixes to the local checkout.
    Called by app.py when the user clicks 'Fix PR Comments'.

    local_code_path: local directory where the PR branch is checked out.
    The agent will fetch comments, read the relevant local files, and call
    replace_in_file() for each fix — but only after showing the proposed change."""
    prompt = "\n".join([
        f"A GitHub PR has reviewer comments (possibly from Copilot) that need to be fixed.",
        f"PR URL: {pr_url}",
        f"Local code is checked out at: {local_code_path}",
        "",
        "FIX PROCESS (follow this order):",
        "1. fetch_pr_review_comments(pr_url) — get all inline review comments",
        "2. list_directory(local_code_path) — see local files",
        "3. For each comment: read_file() the relevant local file to see current code",
        "4. For each comment: propose a concrete fix in your suggested_fix field",
        "5. Call replace_in_file() ONLY for fixes you are confident about",
        "   — if a fix is ambiguous, mark it in code_comments with severity='suggestion' and skip replace_in_file",
        "",
        "Map each reviewer comment to a ReviewComment entry.",
        "Set rule_reference to the reviewer's comment text so the user can trace it back.",
        "If a comment is already addressed in the local code, mark it as a suggestion with evidence.",
    ])

    async with agent.run_mcp_servers():
        result = await agent.run(prompt)
    return result.output


if __name__ == "__main__":
    import asyncio

    review = asyncio.run(run_review(
        code_path="sample_project/src",
        ticket_id=os.getenv("SAMPLE_TICKET", ""),
        prd_path="sample_project/prd.md",
        trd_path="sample_project/trd.md",
    ))

    print(f"\nScore: {review.overall_score}/100")
    print(f"Approved: {review.approved}")
    print(f"\nSummary:\n{review.summary}")
    print(f"\nRequirements ({len(review.requirements_coverage)} checked):")
    for r in review.requirements_coverage:
        icon = "✓" if r.status == "met" else "✗"
        print(f"  {icon} [{r.source}] {r.requirement[:70]} — {r.status}")
    print(f"\nCode Issues ({len(review.code_comments)}):")
    for c in review.code_comments:
        print(f"  [{c.severity.upper()}] {c.file}:{c.line_number} — {c.issue[:60]}")
