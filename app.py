"""FastHTML web UI for the Code Review Assistant."""
import asyncio
from pathlib import Path
from fasthtml.common import (
    fast_app, serve,
    Div, H1, H3, P, Form, Input, Button, Label, Span, Pre, Script,
    Style, Table, Thead, Tbody, Tr, Th, Td,
)
from agent import run_review, run_pr_review, run_pr_fix, replace_in_file, CodeReview, ReviewComment, RequirementCheck

# ── Styles ────────────────────────────────────────────────────────
CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
       background: #0f172a; color: #e2e8f0; min-height: 100vh; }
.container { max-width: 1100px; margin: 0 auto; padding: 24px; }
h1 { font-size: 1.6rem; font-weight: 700; color: #f8fafc; margin-bottom: 4px; }
.subtitle { color: #94a3b8; font-size: 0.9rem; margin-bottom: 28px; }

/* Input form */
.form-card { background: #1e293b; border: 1px solid #334155;
             border-radius: 12px; padding: 24px; margin-bottom: 24px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.form-group { display: flex; flex-direction: column; gap: 6px; }
.form-group label { font-size: 0.8rem; font-weight: 600; color: #94a3b8; text-transform: uppercase; }
.form-group input { background: #0f172a; border: 1px solid #334155; border-radius: 8px;
                    padding: 10px 14px; color: #e2e8f0; font-size: 0.9rem; width: 100%; }
.form-group input:focus { outline: none; border-color: #6366f1; }
.btn-review { background: #6366f1; color: white; border: none; border-radius: 8px;
              padding: 11px 24px; font-size: 0.9rem; font-weight: 600; cursor: pointer;
              margin-top: 8px; width: 100%; }
.btn-review:hover { background: #5558e8; }

/* Loading — htmx-indicator is hidden by default, shown when request is in-flight */
.htmx-indicator { display: none; text-align: center; padding: 40px; color: #94a3b8; }
.htmx-request .htmx-indicator, .htmx-request.htmx-indicator { display: block; }
.spinner { border: 3px solid #334155; border-top-color: #6366f1;
           border-radius: 50%; width: 32px; height: 32px;
           animation: spin 0.8s linear infinite; margin: 0 auto 12px; }
@keyframes spin { to { transform: rotate(360deg); } }

/* Score banner */
.score-banner { background: #1e293b; border: 1px solid #334155; border-radius: 12px;
                padding: 20px 24px; margin-bottom: 20px;
                display: flex; align-items: center; gap: 24px; }
.score-circle { width: 72px; height: 72px; border-radius: 50%; display: flex;
                align-items: center; justify-content: center;
                font-size: 1.4rem; font-weight: 800; flex-shrink: 0; }
.score-high { background: #14532d; color: #86efac; border: 2px solid #22c55e; }
.score-mid  { background: #713f12; color: #fde68a; border: 2px solid #f59e0b; }
.score-low  { background: #7f1d1d; color: #fca5a5; border: 2px solid #ef4444; }
.score-meta { flex: 1; }
.score-title { font-size: 1.1rem; font-weight: 700; margin-bottom: 6px; }
.score-summary { color: #94a3b8; font-size: 0.9rem; line-height: 1.5; }
.badge { display: inline-block; padding: 3px 10px; border-radius: 20px;
         font-size: 0.75rem; font-weight: 700; margin-left: 10px; }
.badge-pass { background: #14532d; color: #86efac; }
.badge-fail { background: #7f1d1d; color: #fca5a5; }

/* Section cards */
.section { background: #1e293b; border: 1px solid #334155; border-radius: 12px;
           padding: 20px 24px; margin-bottom: 16px; }
.section-title { font-size: 1rem; font-weight: 700; margin-bottom: 16px;
                 color: #f8fafc; display: flex; align-items: center; gap: 8px; }

/* Requirements table */
.req-table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
.req-table th { text-align: left; padding: 8px 12px; color: #64748b;
                font-size: 0.75rem; text-transform: uppercase; border-bottom: 1px solid #334155; }
.req-table td { padding: 10px 12px; border-bottom: 1px solid #1e293b; vertical-align: top; }
.req-table tr:last-child td { border-bottom: none; }
.status-met     { color: #22c55e; font-weight: 700; }
.status-partial { color: #f59e0b; font-weight: 700; }
.status-missing { color: #ef4444; font-weight: 700; }
.status-unclear { color: #94a3b8; font-weight: 700; }
.source-badge { padding: 2px 8px; border-radius: 4px; font-size: 0.7rem; font-weight: 700; }
.src-prd  { background: #1d3d5c; color: #7dd3fc; }
.src-trd  { background: #2d1b5e; color: #c4b5fd; }
.src-jira { background: #1a3a2a; color: #6ee7b7; }

/* Code comments */
.comment-card { border: 1px solid #334155; border-radius: 8px;
                padding: 14px 16px; margin-bottom: 12px; }
.sev-critical { border-left: 4px solid #ef4444; }
.sev-major    { border-left: 4px solid #f59e0b; }
.sev-minor    { border-left: 4px solid #3b82f6; }
.sev-suggestion { border-left: 4px solid #6b7280; }
.comment-header { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.sev-label { padding: 2px 8px; border-radius: 4px; font-size: 0.7rem; font-weight: 800; text-transform: uppercase; }
.lbl-critical   { background: #7f1d1d; color: #fca5a5; }
.lbl-major      { background: #713f12; color: #fde68a; }
.lbl-minor      { background: #1e3a5f; color: #93c5fd; }
.lbl-suggestion { background: #1f2937; color: #9ca3af; }
.file-loc { font-family: monospace; font-size: 0.8rem; color: #94a3b8; }
.issue-text { font-size: 0.88rem; color: #e2e8f0; margin-bottom: 8px; }
.fix-block { background: #0f172a; border-radius: 6px; padding: 10px 12px;
             font-family: monospace; font-size: 0.8rem; color: #86efac; margin-bottom: 8px; }
.rule-ref { font-size: 0.75rem; color: #6366f1; }
.btn-apply { background: #14532d; color: #86efac; border: 1px solid #22c55e;
             border-radius: 6px; padding: 6px 14px; font-size: 0.78rem;
             font-weight: 600; cursor: pointer; margin-top: 6px; }
.btn-apply:hover { background: #166534; }
.btn-skip  { background: transparent; color: #64748b; border: 1px solid #334155;
             border-radius: 6px; padding: 6px 14px; font-size: 0.78rem;
             cursor: pointer; margin-top: 6px; margin-left: 8px; }
.applied-msg { color: #22c55e; font-size: 0.8rem; font-weight: 600; margin-top: 6px; }

/* Tabs */
.tabs { display: flex; gap: 4px; margin-bottom: 20px; border-bottom: 1px solid #334155; }
.tab { padding: 10px 20px; font-size: 0.88rem; font-weight: 600; cursor: pointer;
       color: #64748b; border: 1px solid transparent; border-bottom: none;
       border-radius: 8px 8px 0 0; background: transparent; }
.tab.active { color: #f8fafc; background: #1e293b; border-color: #334155; margin-bottom: -1px; }
.tab-panel { display: none; }
.tab-panel.active { display: block; }
"""

app, rt = fast_app(pico=False, hdrs=[Style(CSS)])


def severity_labels(sev: str) -> tuple[str, str]:
    """Returns (card_class, label_class)."""
    return {
        "critical":   ("sev-critical", "lbl-critical"),
        "major":      ("sev-major", "lbl-major"),
        "minor":      ("sev-minor", "lbl-minor"),
        "suggestion": ("sev-suggestion", "lbl-suggestion"),
    }.get(sev, ("sev-minor", "lbl-minor"))


def score_class(score: int) -> str:
    if score >= 75: return "score-high"
    if score >= 50: return "score-mid"
    return "score-low"


def render_requirement(r: RequirementCheck, idx: int) -> Tr:
    src_cls = {"PRD": "src-prd", "TRD": "src-trd", "Jira": "src-jira"}.get(r.source, "src-jira")
    status_cls = f"status-{r.status}"
    icon = {"met": "✓", "partial": "~", "missing": "✗", "unclear": "?"}.get(r.status, "?")
    return Tr(
        Td(Span(r.source, cls=f"source-badge {src_cls}")),
        Td(r.requirement),
        Td(Span(f"{icon} {r.status}", cls=status_cls)),
        Td(r.evidence[:80] if r.evidence else "—", style="color:#94a3b8;font-size:0.8rem"),
        Td(r.gap[:80] if r.gap else "—", style="color:#f87171;font-size:0.8rem"),
    )


def render_comment(c: ReviewComment, idx: int) -> Div:
    card_cls, lbl_cls = severity_labels(c.severity)
    return Div(
        Div(
            Span(c.severity, cls=f"sev-label {lbl_cls}"),
            Span(f"{c.file}:{c.line_number}", cls="file-loc"),
            cls="comment-header"
        ),
        P(c.issue, cls="issue-text"),
        Pre(f"Suggested fix:\n{c.suggested_fix}", cls="fix-block"),
        P(f"Rule: {c.rule_reference}", cls="rule-ref"),
        Div(
            Button(
                "Apply Fix",
                cls="btn-apply",
                hx_post=f"/apply-fix/{idx}",
                hx_target=f"#fix-result-{idx}",
                hx_swap="innerHTML",
                hx_vals=f'{{"file": "{c.file}", "issue": "{c.issue[:40]}", "fix": "{c.suggested_fix[:80]}"}}'
            ),
            Button("Skip", cls="btn-skip",
                   onclick=f"this.parentElement.parentElement.style.opacity='0.4'"),
            Div(id=f"fix-result-{idx}"),
        ),
        cls=f"comment-card {card_cls}",
        id=f"comment-{idx}"
    )


def render_review(review: CodeReview) -> Div:
    score_cls = score_class(review.overall_score)
    approved_badge = Span("APPROVED" if review.approved else "NEEDS WORK",
                          cls=f"badge {'badge-pass' if review.approved else 'badge-fail'}")

    req_rows = [render_requirement(r, i) for i, r in enumerate(review.requirements_coverage)]
    comment_cards = [render_comment(c, i) for i, c in enumerate(review.code_comments)]

    return Div(
        # Score banner
        Div(
            Div(str(review.overall_score), cls=f"score-circle {score_cls}"),
            Div(
                Div(H3("Code Review Complete"), approved_badge, cls="score-title",
                    style="display:flex;align-items:center"),
                P(review.summary, cls="score-summary"),
                cls="score-meta"
            ),
            cls="score-banner"
        ),

        # Requirements compliance
        Div(
            Div("Requirements Compliance", cls="section-title"),
            Table(
                Thead(Tr(Th("Source"), Th("Requirement"), Th("Status"), Th("Evidence"), Th("Gap"))),
                Tbody(*req_rows),
                cls="req-table"
            ),
            Div(
                P(f"PRD: {review.prd_alignment_summary}",
                  style="color:#94a3b8;font-size:0.85rem;margin-top:12px"),
                P(f"TRD: {review.trd_alignment_summary}",
                  style="color:#94a3b8;font-size:0.85rem;margin-top:4px"),
            ),
            cls="section"
        ),

        # Code quality comments
        Div(
            Div(f"Code Quality Issues ({len(review.code_comments)})", cls="section-title"),
            *comment_cards if comment_cards else [P("No code quality issues found.",
                                                    style="color:#22c55e")],
            cls="section"
        ),
        id="review-result"
    )


# ── Routes ────────────────────────────────────────────────────────
@rt("/")
def get():
    tab_js = """
    function showTab(name) {
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        document.querySelector('.tab[data-tab="' + name + '"]').classList.add('active');
        document.getElementById('panel-' + name).classList.add('active');
        document.getElementById('review-result').innerHTML = '';
    }
    """
    return Div(
        H1("Code Review Assistant"),
        P("Reviews code against Jira ticket, PRD, TRD, and coding standards", cls="subtitle"),

        # Tabs
        Div(
            Button("Code Path Review", cls="tab active", data_tab="local",
                   onclick="showTab('local')"),
            Button("Pull Request Review", cls="tab", data_tab="pr",
                   onclick="showTab('pr')"),
            Button("Fix PR Comments", cls="tab", data_tab="fix",
                   onclick="showTab('fix')"),
            cls="tabs"
        ),

        # ── Tab 1: Local path review ──────────────────────────────
        Div(
            Div(
                Form(
                    Div(
                        Div(
                            Label("Code Path"),
                            Input(name="code_path", placeholder="/absolute/path/to/src"),
                            cls="form-group"
                        ),
                        Div(
                            Label("Jira Ticket ID"),
                            Input(name="ticket_id", placeholder="PROJ-123 (optional)"),
                            cls="form-group"
                        ),
                        Div(
                            Label("PRD Path"),
                            Input(name="prd_path", placeholder="/path/to/prd.md (optional)"),
                            cls="form-group"
                        ),
                        Div(
                            Label("TRD Path"),
                            Input(name="trd_path", placeholder="/path/to/trd.md (optional)"),
                            cls="form-group"
                        ),
                        cls="form-grid"
                    ),
                    Button("Run Code Review", cls="btn-review",
                           hx_post="/review", hx_target="#review-result",
                           hx_swap="outerHTML", hx_indicator="#loading"),
                ),
                cls="form-card"
            ),
            id="panel-local", cls="tab-panel active"
        ),

        # ── Tab 2: PR review ──────────────────────────────────────
        Div(
            Div(
                Form(
                    Div(
                        Div(
                            Label("GitHub PR URL"),
                            Input(name="pr_url",
                                  placeholder="https://github.com/owner/repo/pull/123"),
                            cls="form-group", style="grid-column: span 2"
                        ),
                        Div(
                            Label("PRD Path (optional)"),
                            Input(name="pr_prd_path",
                                  placeholder="/path/to/prd.md"),
                            cls="form-group"
                        ),
                        Div(
                            Label("TRD Path (optional)"),
                            Input(name="pr_trd_path",
                                  placeholder="/path/to/trd.md"),
                            cls="form-group"
                        ),
                        cls="form-grid"
                    ),
                    Button("Review Pull Request", cls="btn-review",
                           hx_post="/review-pr", hx_target="#review-result",
                           hx_swap="outerHTML", hx_indicator="#loading"),
                ),
                cls="form-card"
            ),
            id="panel-pr", cls="tab-panel"
        ),

        # ── Tab 3: Fix PR comments ────────────────────────────────
        Div(
            Div(
                Form(
                    Div(
                        Div(
                            Label("GitHub PR URL"),
                            Input(name="fix_pr_url",
                                  placeholder="https://github.com/owner/repo/pull/123"),
                            cls="form-group", style="grid-column: span 2"
                        ),
                        Div(
                            Label("Local Code Path"),
                            Input(name="fix_local_path",
                                  placeholder="/absolute/path/to/local/checkout"),
                            cls="form-group", style="grid-column: span 2"
                        ),
                        cls="form-grid"
                    ),
                    P("Fetches Copilot/reviewer inline comments, reads your local files, and proposes fixes.",
                      style="color:#94a3b8;font-size:0.82rem;margin-bottom:12px"),
                    Button("Fetch & Fix PR Comments", cls="btn-review",
                           hx_post="/fix-pr", hx_target="#review-result",
                           hx_swap="outerHTML", hx_indicator="#loading"),
                ),
                cls="form-card"
            ),
            id="panel-fix", cls="tab-panel"
        ),

        Div(
            Div(cls="spinner"),
            P("Running review — fetching PR, reading changed files, analyzing code..."),
            id="loading", cls="htmx-indicator"
        ),

        Div(id="review-result"),

        Script(tab_js),
        cls="container"
    )


@rt("/review")
async def post(code_path: str, ticket_id: str = "", prd_path: str = "", trd_path: str = ""):
    try:
        review = await run_review(
            code_path=code_path,
            ticket_id=ticket_id or None,
            prd_path=prd_path or None,
            trd_path=trd_path or None,
        )
        return render_review(review)
    except Exception as e:
        return Div(
            Div(
                P("Review failed", style="font-size:1rem;font-weight:700;color:#fca5a5;margin-bottom:8px"),
                P(str(e), style="font-family:monospace;font-size:0.82rem;color:#94a3b8;white-space:pre-wrap"),
                style="background:#7f1d1d;border:1px solid #ef4444;border-radius:10px;padding:20px"
            ),
            id="review-result"
        )


@rt("/review-pr")
async def post(pr_url: str, pr_prd_path: str = "", pr_trd_path: str = ""):
    try:
        review = await run_pr_review(
            pr_url=pr_url,
            prd_path=pr_prd_path or None,
            trd_path=pr_trd_path or None,
        )
        return render_review(review)
    except Exception as e:
        return Div(
            Div(
                P("PR review failed", style="font-size:1rem;font-weight:700;color:#fca5a5;margin-bottom:8px"),
                P(str(e), style="font-family:monospace;font-size:0.82rem;color:#94a3b8;white-space:pre-wrap"),
                style="background:#7f1d1d;border:1px solid #ef4444;border-radius:10px;padding:20px"
            ),
            id="review-result"
        )


@rt("/fix-pr")
async def post(fix_pr_url: str, fix_local_path: str = ""):
    try:
        review = await run_pr_fix(
            pr_url=fix_pr_url,
            local_code_path=fix_local_path,
        )
        return render_review(review)
    except Exception as e:
        return Div(
            Div(
                P("Fix failed", style="font-size:1rem;font-weight:700;color:#fca5a5;margin-bottom:8px"),
                P(str(e), style="font-family:monospace;font-size:0.82rem;color:#94a3b8;white-space:pre-wrap"),
                style="background:#7f1d1d;border:1px solid #ef4444;border-radius:10px;padding:20px"
            ),
            id="review-result"
        )


@rt("/apply-fix/{idx}", methods=["POST"])
async def apply_fix(idx: int, file: str, issue: str, fix: str):
    # In a real flow, this receives the full old_code and new_code
    # Here we return a confirmation message — the user sees what would happen
    return Span(f"Fix logged for manual application: {file}", cls="applied-msg")


if __name__ == "__main__":
    serve(port=5050)
