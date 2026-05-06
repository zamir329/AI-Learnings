"""
CLI entry point for the Code Review Agent.

Usage:
    uv run python main.py                        # web UI (default)
    uv run python main.py --cli                  # CLI review of sample_project
    uv run python main.py --ingest               # re-index past reviews into ChromaDB
    uv run python main.py --eval                 # run LLM-as-a-Judge evaluation
"""
import sys


def main():
    args = set(sys.argv[1:])

    if "--ingest" in args:
        from ingest import ingest
        ingest()

    elif "--eval" in args:
        import asyncio
        from evaluator import run_evaluation
        asyncio.run(run_evaluation())

    elif "--cli" in args:
        import asyncio
        import os
        from agent import run_review

        review = asyncio.run(run_review(
            code_path="sample_project/src",
            ticket_id=os.getenv("SAMPLE_TICKET") or None,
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

    else:
        # Default: start the web UI
        from app import serve
        serve(port=5050)


if __name__ == "__main__":
    main()
