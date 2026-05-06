#!/usr/bin/env python3
"""
Example script to analyze a bug report and suggest improvements
"""
import os
import sys

# Add bug_categorizer_agent to path
bug_categorizer_path = os.path.join(os.path.dirname(__file__), 'bug_categorizer_agent')
sys.path.insert(0, bug_categorizer_path)

# Import directly from the agent subdirectory
from agent.bug_intelligence_agent import BugIntelligenceAgent

def analyze_bug_report(bug_report_path):
    """Analyze a bug report and suggest improvements"""
    
    # Load the agent
    specs_dir = os.path.join(os.path.dirname(__file__), 'bug_categorizer_agent', 'specs')
    product_docs_dir = os.path.join(os.path.dirname(__file__), 'bug_categorizer_agent', 'product_docs')
    bug_reports_dir = os.path.join(os.path.dirname(__file__), 'bug_reports')
    
    agent = BugIntelligenceAgent(specs_dir, product_docs_dir, bug_reports_dir)
    
    # Read the sample bug report
    with open(bug_report_path, 'r', encoding='utf-8') as f:
        bug_content = f.read()
    
    print("=" * 80)
    print("BUG REPORT ANALYSIS")
    print("=" * 80)
    print("\n📋 ORIGINAL BUG REPORT:")
    print("-" * 80)
    print(bug_content)
    print("-" * 80)
    
    # Extract bug title and description
    import re
    title_match = re.search(r'[#*\s]*Title:\s*(.*)', bug_content, re.IGNORECASE)
    description_match = re.search(r'[#*\s]*Description:\s*(.*?)(?=\n\n|\Z)', bug_content, re.IGNORECASE | re.DOTALL)
    
    bug_title = title_match.group(1).strip() if title_match else "Unknown"
    bug_description = description_match.group(1).strip() if description_match else "Unknown"
    
    bug_text = f"{bug_title}. {bug_description}"
    
    # Analyze the bug
    print("\n🔍 ANALYSIS RESULTS:")
    print("-" * 80)
    
    analysis = agent.categorize_bug(bug_text)
    print(f"Bug Type: {analysis.get('type', 'N/A')}")
    print(f"Reason: {analysis.get('reason', 'N/A')}")
    print(f"Root Cause: {analysis.get('root_cause', 'N/A')}")
    
    # Suggest improvements
    print("\n✅ SUGGESTED IMPROVEMENTS FOR THIS BUG REPORT:")
    print("-" * 80)
    
    improvements = get_bug_report_improvements(bug_content)
    for i, improvement in enumerate(improvements, 1):
        print(f"{i}. {improvement}")
    
    # Show example of improved bug report
    print("\n📝 IMPROVED BUG REPORT EXAMPLE:")
    print("-" * 80)
    print(get_improved_bug_template())
    
    print("\n" + "=" * 80)

def get_bug_report_improvements(bug_report):
    """Analyze bug report and return list of improvement suggestions"""
    improvements = []
    
    bug_lower = bug_report.lower()
    
    # Check for missing fields
    missing_items = []
    
    if 'severity' not in bug_lower and 'priority' not in bug_lower:
        missing_items.append("Severity/Priority level (Critical, High, Medium, Low)")
    
    if 'reproduce' not in bug_lower and 'steps' not in bug_lower and 'reproduction' not in bug_lower:
        missing_items.append("Steps to Reproduce - clear, numbered steps")
    
    if 'expected' not in bug_lower:
        missing_items.append("Expected Behavior - what should happen")
    
    if 'actual' not in bug_lower and 'error' not in bug_lower:
        missing_items.append("Actual Behavior - what actually happens")
    
    if 'environment' not in bug_lower and 'version' not in bug_lower and 'browser' not in bug_lower:
        missing_items.append("Environment details (Browser, OS, Version, etc.)")
    
    if 'attachment' not in bug_lower and 'screenshot' not in bug_lower and 'image' not in bug_lower and 'log' not in bug_lower:
        missing_items.append("Attachments or Evidence (screenshots, logs, error messages)")
    
    if missing_items:
        improvements.append(f"⚠️  MISSING FIELDS: Add the following fields to make the bug report more complete:")
        for item in missing_items:
            improvements.append(f"   - {item}")
    
    # Check for vagueness
    if 'cannot' in bug_lower or 'not working' in bug_lower or 'issue' in bug_lower:
        improvements.append("🎯 BE SPECIFIC: Replace vague terms like 'not working' with specific error messages or behavior")
    
    if 'it' in bug_lower or 'something' in bug_lower:
        improvements.append("📍 ADD CONTEXT: Specify exactly what 'it' refers to (which button, field, page, etc.)")
    
    # Check for actionable details
    if len(bug_report) < 200:
        improvements.append("📄 EXPAND DETAILS: Provide more detailed information about the issue (currently too brief)")
    
    # Suggestions for technical details
    improvements.append("🔧 TECHNICAL DETAILS: Include exact error messages, error codes, or system logs")
    improvements.append("🔄 CONSISTENCY: Specify whether the issue is reproducible consistently or intermittently")
    improvements.append("📊 IMPACT: Mention how many users are affected or business impact")
    improvements.append("🌐 SCOPE: Clarify if issue occurs in all environments or only specific ones (staging, prod, etc.)")
    
    return improvements

def get_improved_bug_template():
    """Return an improved bug report template"""
    template = """# Title: Cannot download IP after contract execution

## Priority/Severity
**Severity:** High
**Priority:** P1

## Description
After contract execution, the download link for IP documents is not enabled in the portal, preventing users from accessing the files they are entitled to.

## Steps to Reproduce
1. Log in to the portal as a user with an active contract
2. Navigate to the "Downloads" section
3. Locate the contract #C-12345 (Acme Corp)
4. Verify the entitlement shows as "Active"
5. Attempt to click the "Download IP" button
6. Observe the result (see Actual Behavior)

## Expected Behavior
The "Download IP" button should be enabled (clickable) and should initiate a download of the IP documents within 2-3 seconds.

## Actual Behavior
The "Download IP" button remains disabled (greyed out) with no visual feedback or error message.
Alternative: Button is clickable but shows error "403 Forbidden" after clicking.

## Environment
- Browser: Chrome v125.0.6422.142
- OS: Windows 10 Pro
- Portal Version: v2.3.1
- Timestamp of Occurrence: 2026-04-25 14:30 UTC

## Root Cause Analysis (if known)
The contract execution notification may not be properly triggering the entitlement cache refresh.

## Impact
- Users affected: Acme Corp (and potentially others with similar contracts)
- Business impact: Customers cannot access purchased IP, creating support escalations
- Reproducibility: 100% - occurs for every contract executed after 2026-04-24

## Attachments
- screenshot_disabled_button.png - Shows disabled state of download button
- error_logs.txt - Server logs from time of issue
- video_reproduction.mp4 - Screen recording of reproduction steps

## Additional Context
- Reporter: Zameer P
- Report Date: 2026-04-25
- Related tickets: #SUPPORT-8901, #INCIDENT-443"""
    return template

if __name__ == "__main__":
    # Change to the bug_categorizer_agent directory for proper imports
    original_dir = os.getcwd()
    os.chdir(os.path.join(os.path.dirname(__file__), 'bug_categorizer_agent'))
    
    bug_report_path = os.path.join(
        os.path.dirname(__file__), 
        'bug_reports', 
        'sample_bug.md'
    )
    
    if os.path.exists(bug_report_path):
        analyze_bug_report(bug_report_path)
    else:
        print(f"❌ Bug report not found at: {bug_report_path}")
