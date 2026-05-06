import sys
import os
import pandas as pd
from agent.bug_intelligence_agent import BugIntelligenceAgent

def main():
    specs_dir = os.path.join(os.path.dirname(__file__), 'specs')
    product_docs_dir = os.path.join(os.path.dirname(__file__), 'product_docs')
    bug_reports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bug_reports'))
    excel_path = sys.argv[1] if len(sys.argv) > 1 else '../adp_sample_bugs.xlsx'
    output_path = sys.argv[2] if len(sys.argv) > 2 else 'categorized_bugs_output.xlsx'
    agent = BugIntelligenceAgent(specs_dir, product_docs_dir, bug_reports_dir)
    results = agent.categorize_bugs_from_excel(excel_path)
    df = pd.DataFrame(results)
    # Ensure root_cause is included in output
    if 'root_cause' not in df.columns:
        df['root_cause'] = ''
    df.to_excel(output_path, index=False)
    print(f"Categorized bug results saved to {output_path}")

if __name__ == "__main__":
    main()
