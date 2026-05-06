import sys
import os
from agent.bug_intelligence_agent import BugIntelligenceAgent

def main():
    specs_dir = os.path.join(os.path.dirname(__file__), 'specs')
    product_docs_dir = os.path.join(os.path.dirname(__file__), 'product_docs')
    bug_reports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bug_reports'))
    excel_path = sys.argv[1] if len(sys.argv) > 1 else '../adp_sample_bugs.xlsx'
    agent = BugIntelligenceAgent(specs_dir, product_docs_dir, bug_reports_dir)
    results = agent.categorize_bugs_from_excel(excel_path)
    for i, result in enumerate(results):
        print(f"Bug {i+1}: {result['bug_report']}")
        print(f"Type: {result['type']}")
        print(f"Reason: {result['reason']}")
        print(f"Root Cause: {result.get('root_cause', 'N/A')}\n")

if __name__ == "__main__":
    main()
