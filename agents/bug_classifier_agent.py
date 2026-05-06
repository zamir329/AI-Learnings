"""
Agent to classify and clarify bug reports based on business requirements and product/functional specs.

- Reads markdown specs from /specs and /product_specs
- Accepts a bug report (title, description, context)
- Categorizes as: bug, service request, new request, change request, not a bug, etc.
- Validates against requirements/specs and provides clarity on the bug type
- Returns structured output: {type, reason, related_spec, confidence, suggestions}
"""
import os
from typing import Dict, Any

import daksh  # Assumes daksh is a framework for agentic workflows

SPECS_DIR = os.path.join(os.path.dirname(__file__), '..', 'specs')
PRODUCT_SPECS_DIR = os.path.join(os.path.dirname(__file__), '..', 'product_specs')

CATEGORIES = [
    "bug", "service request", "new request", "change request", "not a bug"
]

def load_specs() -> str:
    """Concatenate all .md files from specs and product_specs."""
    text = ""
    for folder in [SPECS_DIR, PRODUCT_SPECS_DIR]:
        for fname in os.listdir(folder):
            if fname.endswith('.md'):
                with open(os.path.join(folder, fname), encoding='utf-8') as f:
                    text += f"\n# {fname}\n" + f.read() + "\n"
    return text

@daksh.agent
class BugClassifierAgent:
    """Classifies and clarifies bug reports."""
    def classify(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Args:
            bug_report: dict with 'title', 'description', 'context' (optional)
        Returns:
            dict: {type, reason, related_spec, confidence, suggestions}
        """
        specs_text = load_specs()
        # Here you would use daksh's LLM or rules to classify
        # For now, just a stub
        return {
            "type": "bug",  # or other category
            "reason": "Stub: match found in requirements.",
            "related_spec": "FR-001",
            "confidence": 0.8,
            "suggestions": ["Check requirement FR-001 for compliance."]
        }
