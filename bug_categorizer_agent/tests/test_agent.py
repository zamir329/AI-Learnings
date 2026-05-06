# Example test for BugIntelligenceAgent
import os
from agent.bug_intelligence_agent import BugIntelligenceAgent

def test_categorize_bug():
    specs_dir = os.path.join(os.path.dirname(__file__), '../specs')
    product_docs_dir = os.path.join(os.path.dirname(__file__), '../product_docs')
    agent = BugIntelligenceAgent(specs_dir, product_docs_dir)
    bug = "System throws error when saving customer profile."
    result = agent.categorize_bug(bug)
    assert result['type'] in ["Bug", "Not a Bug", "Other"]
