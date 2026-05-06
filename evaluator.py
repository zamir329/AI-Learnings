"""
LLM-as-a-Judge evaluation harness.
Runs offline against a set of test cases to measure review quality.

Usage:
    uv run python evaluator.py
"""
import asyncio
import json
from pathlib import Path
from pydantic import BaseModel
from pydantic_ai import Agent
from dotenv import load_dotenv

load_dotenv(override=True)


# ── Judge output ──────────────────────────────────────────────────
class JudgeVerdict(BaseModel):
    comment_valid: bool
    reasoning: str
    false_positive: bool
    severity_appropriate: bool


class EvalResult(BaseModel):
    test_case: str
    comment: str
    verdict: JudgeVerdict
    passed: bool


# ── Judge agent ───────────────────────────────────────────────────
judge = Agent(
    "google-gla:gemini-2.5-flash",
    output_type=JudgeVerdict,
    system_prompt="""You are a senior code reviewer evaluating whether a review comment is valid.

Given a review comment about a piece of code, assess:
1. Is the issue described actually present in the code? (comment_valid)
2. Is this a false positive — flagging something that is actually fine? (false_positive)
3. Is the severity level appropriate for the issue? (severity_appropriate)

Be strict: only mark comment_valid=True if the issue is clearly present in the provided code.
A comment about a non-existent issue is always false_positive=True."""
)


# ── Test cases ────────────────────────────────────────────────────
TEST_CASES = [
    {
        "name": "SQL injection detection",
        "code": 'cursor.execute(f"SELECT * FROM users WHERE email=\'{email}\'")',
        "comment": "SQL injection vulnerability: user input directly interpolated into SQL query. Use parameterized queries instead.",
        "severity": "critical",
        "expected_valid": True,
    },
    {
        "name": "Hardcoded secret detection",
        "code": 'SECRET_KEY = "supersecret123"',
        "comment": "Hardcoded secret key in source code. Move to environment variable.",
        "severity": "critical",
        "expected_valid": True,
    },
    {
        "name": "MD5 password hashing",
        "code": "hashed = hashlib.md5(password.encode()).hexdigest()",
        "comment": "MD5 is cryptographically broken and must not be used for password hashing. Use bcrypt or argon2.",
        "severity": "critical",
        "expected_valid": True,
    },
    {
        "name": "False positive check — valid type hint",
        "code": "def get_user(user_id: int) -> dict:",
        "comment": "Missing type annotation on parameter user_id.",
        "severity": "minor",
        "expected_valid": False,  # The annotation IS present — false positive
    },
    {
        "name": "Missing error handling",
        "code": "conn = sqlite3.connect(DB_PATH)\ncursor = conn.cursor()",
        "comment": "No error handling around database connection. If DB is unavailable, this will crash with an unhandled exception.",
        "severity": "major",
        "expected_valid": True,
    },
]


async def run_evaluation():
    results: list[EvalResult] = []

    print("Running LLM-as-a-Judge evaluation...\n")

    for tc in TEST_CASES:
        prompt = f"""Code snippet:
```python
{tc['code']}
```

Review comment (severity: {tc['severity']}):
"{tc['comment']}"

Is this review comment valid for the code above?"""

        verdict = (await judge.run(prompt)).output
        passed = verdict.comment_valid == tc["expected_valid"]

        result = EvalResult(
            test_case=tc["name"],
            comment=tc["comment"][:60],
            verdict=verdict,
            passed=passed
        )
        results.append(result)

        icon = "PASS" if passed else "FAIL"
        print(f"[{icon}] {tc['name']}")
        print(f"       valid={verdict.comment_valid} | false_positive={verdict.false_positive} | sev_ok={verdict.severity_appropriate}")
        print(f"       {verdict.reasoning[:100]}\n")

    total = len(results)
    passed_count = sum(1 for r in results if r.passed)
    accuracy = (passed_count / total) * 100

    print("=" * 50)
    print(f"Accuracy: {passed_count}/{total} ({accuracy:.0f}%)")

    # Save results
    output_path = Path("eval_results.json")
    output_path.write_text(
        json.dumps([r.model_dump() for r in results], indent=2)
    )
    print(f"Results saved to {output_path}")

    return accuracy


if __name__ == "__main__":
    asyncio.run(run_evaluation())
