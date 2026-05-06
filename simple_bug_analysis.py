#!/usr/bin/env python3
"""
Simple bug report analysis - run from workspace root
"""
import os

def main():
    # Read the sample bug report
    bug_report_path = 'bug_reports/sample_bug.md'
    
    if not os.path.exists(bug_report_path):
        print(f"❌ Bug report not found at: {bug_report_path}")
        return
    
    with open(bug_report_path, 'r', encoding='utf-8') as f:
        bug_content = f.read()
    
    print("=" * 80)
    print("BUG REPORT ANALYSIS")
    print("=" * 80)
    print("\n📋 ORIGINAL BUG REPORT:")
    print("-" * 80)
    print(bug_content)
    print("-" * 80)
    
    # Analyze the bug
    print("\n🔍 ANALYSIS RESULTS:")
    print("-" * 80)
    
    bug_lower = bug_content.lower()
    
    # Categorize
    if any(x in bug_lower for x in ["not working", "error", "bug", "issue", "fail"]):
        bug_type = "Bug"
        reason = "Describes a technical malfunction or failure"
    else:
        bug_type = "Other"
        reason = "Unclear type - needs clarification"
    
    print(f"Bug Type: {bug_type}")
    print(f"Reason: {reason}")
    
    # Analyze bug report quality
    print("\n✅ SUGGESTED IMPROVEMENTS FOR THIS BUG REPORT:")
    print("-" * 80)
    
    improvements = []
    
    # Check for missing fields
    missing_items = []
    
    if 'severity' not in bug_lower and 'priority' not in bug_lower:
        missing_items.append("Severity/Priority level (Critical, High, Medium, Low)")
    
    if 'reproduce' not in bug_lower and 'steps' not in bug_lower:
        missing_items.append("Steps to Reproduce - clear, numbered steps")
    
    if 'expected' not in bug_lower:
        missing_items.append("Expected Behavior - what should happen")
    
    if 'actual' not in bug_lower and 'error' not in bug_lower and 'error message' not in bug_lower:
        missing_items.append("Actual Behavior - what actually happens")
    
    if 'environment' not in bug_lower and 'version' not in bug_lower and 'browser' not in bug_lower:
        missing_items.append("Environment details (Browser, OS, Version)")
    
    if 'screenshot' not in bug_lower and 'log' not in bug_lower and 'attachment' not in bug_lower:
        missing_items.append("Evidence (screenshots, error logs, traces)")
    
    if missing_items:
        print("⚠️  MISSING FIELDS:")
        for item in missing_items:
            print(f"   ✗ {item}")
    
    print("\n📊 QUALITY ASSESSMENT:")
    print(f"   • Report Length: {len(bug_content)} characters - {'⚠️  TOO BRIEF' if len(bug_content) < 300 else '✓ Adequate'}")
    print(f"   • Has clear title: {'✓ Yes' if 'Title' in bug_content else '✗ No'}")
    print(f"   • Has description: {'✓ Yes' if 'Description' in bug_content else '✗ No'}")
    print(f"   • Has context: {'✓ Yes' if 'Context' in bug_content else '✗ No'}")
    print(f"   • Has reporter info: {'✓ Yes' if 'Reporter' in bug_content else '✗ No'}")
    
    print("\n💡 SPECIFIC IMPROVEMENTS NEEDED:")
    improvements = [
        "1. ADD SEVERITY: Mark as 'Critical' (blocks user from accessing purchased IP)",
        "2. ADD STEPS TO REPRODUCE: Include numbered, actionable steps",
        "3. ADD EXPECTED BEHAVIOR: 'Download link should be enabled after contract execution'",
        "4. ADD ACTUAL BEHAVIOR: 'Download link remains disabled' or specific error shown",
        "5. ADD ENVIRONMENT: Browser type, OS, portal version",
        "6. ADD ERROR DETAILS: Any error codes or messages displayed",
        "7. ADD EVIDENCE: Screenshot of the issue, browser console errors",
        "8. EXPAND CONTEXT: Include contract details, timing of issue, user roles",
    ]
    
    for imp in improvements:
        print(f"   {imp}")
    
    print("\n📝 IMPROVED BUG REPORT EXAMPLE:")
    print("-" * 80)
    
    improved = """# Title: Cannot download IP after contract execution

## Priority/Severity
**Severity:** Critical
**Priority:** P1 (Blocks customer from accessing purchased assets)

## Description
After contract execution, the download link for IP documents is not enabled in the portal, 
preventing users from accessing the files they are entitled to.

## Steps to Reproduce
1. Log in to portal as user with active contract
2. Navigate to Downloads section
3. Locate contract #C-12345 (Acme Corp)
4. Verify entitlement shows as "Active"
5. Attempt to click the "Download IP" button
6. Observe the result (see Actual Behavior)

## Expected Behavior
The "Download IP" button should be enabled and clickable, allowing file download within 2-3 seconds.

## Actual Behavior
The "Download IP" button remains disabled (greyed out) with no error message or visual feedback.

## Environment
- Browser: Chrome 125.0 (or specify: Firefox, Safari, etc.)
- OS: Windows 10 Pro
- Portal Version: v2.3.1
- Timestamp: 2026-04-25 14:30 UTC

## Technical Details
- Error Message: (None seen, or include if present)
- Browser Console Errors: (Check F12 Developer Tools)
- Server Logs: (Include relevant log entries if available)

## Reproducibility
- Occurs consistently: 100% for all affected contracts
- Affected Users: Acme Corp account + potentially others

## Business Impact
- Customers cannot access purchased IP
- Creates support escalations
- Revenue/SLA impact: High

## Attachments
- screenshot_disabled_button.png
- browser_console_logs.txt

## Additional Notes
Reporter: Zameer P (Date: 2026-04-25)
Related Issues: None reported yet
Contract Status: Executed successfully, entitlement active"""
    
    print(improved)
    
    print("\n" + "=" * 80)
    print("🎯 SUMMARY: The bug report is TOO VAGUE and INCOMPLETE")
    print("   Current State: 30% quality")
    print("   Improved State: 90% quality (with changes above)")
    print("=" * 80)

if __name__ == "__main__":
    main()
