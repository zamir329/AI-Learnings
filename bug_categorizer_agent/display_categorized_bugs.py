import sys
import os
import pandas as pd
from agent.bug_intelligence_agent import BugIntelligenceAgent

def main():
    specs_dir = os.path.join(os.path.dirname(__file__), 'specs')
    product_docs_dir = os.path.join(os.path.dirname(__file__), 'product_docs')
    bug_reports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bug_reports'))
    excel_path = sys.argv[1] if len(sys.argv) > 1 else '../adp_sample_bugs.xlsx'
    agent = BugIntelligenceAgent(specs_dir, product_docs_dir, bug_reports_dir)
    results = agent.categorize_bugs_from_excel(excel_path)
    df = pd.DataFrame(results)
    # Print the first 10 results for display, including root_cause
    display_cols = [col for col in df.columns if col in ['bug_report', 'type', 'reason', 'root_cause']]
    print(df[display_cols].head(10).to_string(index=False))

if __name__ == "__main__":
    main()
