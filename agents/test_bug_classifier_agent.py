"""
Test for BugClassifierAgent
"""
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))
from bug_classifier_agent import BugClassifierAgent

def test_classify_sample_bug():
    agent = BugClassifierAgent()
    bug_report = {
        "title": "Cannot download IP after contract execution",
        "description": "Customer reports that after contract execution, the download link is not enabled in the portal.",
        "context": "Customer: Acme Corp; Contract: #C-12345; Entitlement: Active"
    }
    result = agent.classify(bug_report)
    assert result["type"] in ["bug", "service request", "new request", "change request", "not a bug"]
    assert "reason" in result
    assert "confidence" in result
    print(result)

if __name__ == "__main__":
    test_classify_sample_bug()
