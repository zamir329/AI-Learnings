import os
import glob
import re
import pandas as pd
import markdown
from typing import List, Dict


class BugIntelligenceAgent:
    def __init__(self, specs_dir: str, product_docs_dir: str, bug_reports_dir: str = None):
        self.specs_text = self._load_markdown_files(specs_dir)
        self.product_docs_text = self._load_markdown_files(product_docs_dir)
        self.historical_bugs = self._load_historical_bugs(bug_reports_dir) if bug_reports_dir else []

    def _load_historical_bugs(self, bug_reports_dir: str):
        """Load bug reports from markdown files in the bug_reports directory."""
        bugs = []
        if not bug_reports_dir or not os.path.isdir(bug_reports_dir):
            return bugs
        for md_file in glob.glob(os.path.join(bug_reports_dir, '*.md')):
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
                title = self._extract_md_field(content, 'Title')
                description = self._extract_md_field(content, 'Description')
                context = self._extract_md_field(content, 'Context')
                bugs.append({
                    'title': title,
                    'description': description,
                    'context': context,
                    'raw': content
                })
        return bugs

    def _extract_md_field(self, content: str, field: str) -> str:
        """Extract a field from markdown content."""
        import re
        pattern = rf"[#* ]*{field}[:：]?\s*(.*)"
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return ""

    def _load_markdown_files(self, directory: str) -> str:
        text = ""
        for md_file in glob.glob(os.path.join(directory, '*.md')):
            with open(md_file, 'r', encoding='utf-8') as f:
                text += f.read() + "\n"
        return text

    def categorize_bug(self, bug_report: str) -> Dict[str, str]:
        result = self._classify_text(bug_report)
        result["root_cause"] = self.suggest_root_cause(bug_report)
        return result

    def analyze_bug_record(self, record: Dict[str, str]) -> Dict[str, str]:
        bug_id = record.get('Bug ID', '')
        title = record.get('Title', '')
        description = record.get('Description', '')
        steps = record.get('Steps to Reproduce', '')
        expected = record.get('Expected Result', '')
        actual = record.get('Actual Result', '')
        severity = record.get('Severity', '')
        module = record.get('Module', '')

        combined_text = ' '.join(
            value for value in [title, description, steps, expected, actual, severity, module] if value
        )
        result = self._classify_text(combined_text)
        result["bug_id"] = bug_id
        result["title"] = title
        result["severity"] = severity
        result["module"] = module
        result["root_cause"] = self._suggest_record_root_cause(record, result)
        return result

    def _classify_text(self, bug_report: str) -> Dict[str, str]:
        bug_lower = bug_report.lower()
        requirement_refs = self._extract_requirement_refs(bug_report)
        duplicate_of = self._extract_duplicate_reference(bug_report)

        if duplicate_of:
            return {
                "type": "Duplicate",
                "subtype": "Existing Defect",
                "reason": f"Report explicitly states this issue duplicates {duplicate_of}.",
                "recommended_action": f"Link this ticket to {duplicate_of} and close it as a duplicate.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": duplicate_of,
            }

        if self._is_out_of_scope_request(bug_lower):
            return {
                "type": "Not a Bug",
                "subtype": "Out of Scope",
                "reason": "Requested capability is explicitly outside the current ADP scope or deferred to a later phase.",
                "recommended_action": "Close as out of scope and route to product planning only if the capability is still desired.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if self._is_new_request(bug_lower):
            return {
                "type": "New Request",
                "subtype": "Backlog Candidate",
                "reason": "Report asks for capability or UX behavior that is not described as a requirement defect.",
                "recommended_action": "Route to the product backlog for scope and prioritization review.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if self._is_expected_behavior(bug_lower):
            return {
                "type": "Not a Bug",
                "subtype": "Expected Behavior",
                "reason": "The reported behavior matches an explicit business rule or an intentional security control.",
                "recommended_action": "Close with a requirement citation and clarify the expected behavior to the reporter.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if self._is_environment_issue(bug_lower):
            return {
                "type": "Other",
                "subtype": "Environment or Configuration",
                "reason": "Symptoms point to an environment-specific dependency or configuration problem rather than a product logic defect.",
                "recommended_action": "Route to environment or integration owners to verify configuration, connectivity, and secrets.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if self._needs_more_evidence(bug_lower):
            return {
                "type": "Other",
                "subtype": "Needs More Evidence",
                "reason": "The report is not reproducible yet and lacks enough evidence to confirm a product defect.",
                "recommended_action": "Request exact repro values, screenshots, timestamps, and logs before opening an implementation fix.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if self._is_known_bug(bug_lower, requirement_refs):
            return {
                "type": "Bug",
                "subtype": self._infer_bug_subtype(bug_lower),
                "reason": self._build_bug_reason(requirement_refs),
                "recommended_action": "Open or keep an engineering defect and triage root cause against the affected workflow or integration.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if any(x in bug_lower for x in ["feature request", "new feature", "enhancement"]):
            return {
                "type": "New Request",
                "subtype": "Backlog Candidate",
                "reason": "Describes a new feature or enhancement.",
                "recommended_action": "Route to the product backlog for prioritization.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if any(x in bug_lower for x in ["change request", "update", "modify", "improvement"]):
            return {
                "type": "Change Request",
                "subtype": "Existing Capability Change",
                "reason": "Describes a change to existing functionality.",
                "recommended_action": "Review as a scoped change request rather than a defect.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if any(x in bug_lower for x in ["service request", "support", "help", "how to"]):
            return {
                "type": "Service Request",
                "subtype": "Support",
                "reason": "User is asking for support or service.",
                "recommended_action": "Route to support for operational help.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        if any(x in bug_lower for x in ["not working", "error", "bug", "issue", "fail", "incorrect", "unexpected"]):
            if self._is_covered_by_spec(bug_lower):
                return {
                    "type": "Bug",
                    "subtype": "Functional",
                    "reason": "Behavior contradicts documented requirements or product rules.",
                    "recommended_action": "Triages as a product defect.",
                    "requirement_refs": ", ".join(requirement_refs),
                    "duplicate_of": "",
                }
            return {
                "type": "Not a Bug",
                "subtype": "Unsupported Expectation",
                "reason": "Behavior is not covered by the current requirements or product documents.",
                "recommended_action": "Clarify the expected behavior or raise a backlog request if needed.",
                "requirement_refs": ", ".join(requirement_refs),
                "duplicate_of": "",
            }

        return {
            "type": "Other",
            "subtype": "Manual Review",
            "reason": "Could not categorize confidently. Needs manual review.",
            "recommended_action": "Review the report manually.",
            "requirement_refs": ", ".join(requirement_refs),
            "duplicate_of": "",
        }

    def _extract_requirement_refs(self, bug_report: str) -> List[str]:
        refs = re.findall(r'\b(?:BR|NFR)-\d+\b', bug_report)
        return sorted(set(refs))

    def _extract_duplicate_reference(self, bug_report: str) -> str:
        match = re.search(r'\bduplicate(?:s|d)?\s+(?:of\s+)?(BUG-\d+)\b', bug_report, re.IGNORECASE)
        if match:
            return match.group(1).upper()
        match = re.search(r'\balready\s+raised.*?(BUG-\d+)\b', bug_report, re.IGNORECASE)
        if match:
            return match.group(1).upper()
        match = re.search(r'\bidentical\s+symptoms.*?(BUG-\d+)\b', bug_report, re.IGNORECASE)
        if match:
            return match.group(1).upper()
        return ""

    def _is_out_of_scope_request(self, bug_lower: str) -> bool:
        scope_signals = [
            "out-of-scope",
            "out of scope",
            "phase 2",
            "explicitly excluded",
            "excluded from the adp scope",
            "financial invoicing",
            "support ticketing system integration",
            "mobile applications",
        ]
        request_signals = [
            "expects",
            "want",
            "requests the ability",
            "should",
            "no ",
        ]
        return any(signal in bug_lower for signal in scope_signals) and any(
            signal in bug_lower for signal in request_signals
        )

    def _is_new_request(self, bug_lower: str) -> bool:
        request_signals = [
            "new feature",
            "new request",
            "requests the ability",
            "want a real-time badge",
            "summary widget",
            "bulk export option",
            "no such export feature",
            "not included in the current requirements",
            "current requirements do not specify",
            "not covered in the current scope",
        ]
        bug_signals = ["explicitly excluded", "out-of-scope", "out of scope", "phase 2"]
        return any(signal in bug_lower for signal in request_signals) and not any(
            signal in bug_lower for signal in bug_signals
        )

    def _is_expected_behavior(self, bug_lower: str) -> bool:
        signals = [
            "is intentional",
            "deliberate business rule",
            "explicitly states",
            "consistent with the platform",
            "no requirement specifies a longer",
            "per br-017",
            "br-021 explicitly states",
            "br-006",
            "corporate email required",
        ]
        return any(signal in bug_lower for signal in signals)

    def _is_environment_issue(self, bug_lower: str) -> bool:
        strong_signals = [
            "staging environment",
            "production is unaffected",
            "misconfigured",
            "unreachable",
            "service unavailable",
        ]
        if any(signal in bug_lower for signal in strong_signals):
            return True
        return "endpoint" in bug_lower and any(
            signal in bug_lower for signal in ["credentials", "connectivity", "configuration"]
        )

    def _needs_more_evidence(self, bug_lower: str) -> bool:
        signals = [
            "single occurrence",
            "unable to reproduce",
            "not occurred again",
            "no relevant errors appear",
            "no further evidence",
            "possible transient",
            "not reproduced since",
            "was unable to recreate",
        ]
        return any(signal in bug_lower for signal in signals)

    def _is_known_bug(self, bug_lower: str, requirement_refs: List[str]) -> bool:
        if any(ref in requirement_refs for ref in ["BR-013", "BR-015", "BR-009", "NFR-012"]):
            return True
        defect_signals = [
            "continues to display",
            "not received or processed",
            "never trigger",
            "bypassed",
            "information disclosure",
            "null value in the expiry_date field",
            "date comparison exception",
            "download blocked",
            "pending signature",
        ]
        return any(signal in bug_lower for signal in defect_signals)

    def _infer_bug_subtype(self, bug_lower: str) -> str:
        if any(signal in bug_lower for signal in ["mfa", "restricted", "custom-visibility", "nda", "access"]):
            return "Access Control"
        if any(signal in bug_lower for signal in ["docusign", "webhook", "callback", "integration"]):
            return "Integration"
        if any(signal in bug_lower for signal in ["migration", "legacy system", "null value", "expiry_date"]):
            return "Data Migration"
        if any(signal in bug_lower for signal in ["download", "delivery", "packaging"]):
            return "Delivery Workflow"
        return "Functional"

    def _build_bug_reason(self, requirement_refs: List[str]) -> str:
        if requirement_refs:
            refs = ", ".join(requirement_refs)
            return f"Behavior contradicts documented requirement(s): {refs}."
        return "Behavior contradicts the documented workflow or product rules."

    def _suggest_record_root_cause(self, record: Dict[str, str], result: Dict[str, str]) -> str:
        combined_text = ' '.join(
            str(record.get(key, ''))
            for key in ['Title', 'Description', 'Expected Result', 'Actual Result']
        )
        bug_lower = combined_text.lower()

        if result.get("type") == "Duplicate":
            return f"Likely same underlying defect as {result.get('duplicate_of', 'an existing issue')}."
        if "webhook" in bug_lower or "docusign" in bug_lower:
            return "Likely DocuSign callback or webhook processing failure blocking contract state transition."
        if "mfa" in bug_lower or "sso" in bug_lower:
            return "Likely onboarding path bypasses MFA enrollment gate for first-time SSO users."
        if "custom-visibility" in bug_lower or "metadata" in bug_lower:
            return "Likely search filtering is not applying entitlement checks before returning catalog metadata."
        if "nda" in bug_lower and "expiry" in bug_lower:
            return "Likely NDA expiry state is not revoking catalog-access entitlements as required."
        if "migration" in bug_lower or "legacy system" in bug_lower or "expiry_date" in bug_lower:
            return "Likely legacy migration left invalid entitlement data that the validation code does not guard against."
        if "staging" in bug_lower and "service unavailable" in bug_lower:
            return "Likely staging compliance endpoint or credentials are misconfigured."
        return self.suggest_root_cause(combined_text)

    def suggest_root_cause(self, bug_report: str) -> str:
        """Suggest a root cause based on historical bug reports."""
        if not self.historical_bugs:
            return "No historical data available."
        import difflib
        candidates = []
        for bug in self.historical_bugs:
            # Use description and title for similarity
            text = (bug.get('title', '') or '') + ' ' + (bug.get('description', '') or '')
            score = difflib.SequenceMatcher(None, bug_report.lower(), text.lower()).ratio()
            candidates.append((score, bug))
        candidates.sort(reverse=True, key=lambda x: x[0])
        best_score, best_bug = candidates[0]
        if best_score > 0.4:
            # Use context or description as root cause hint
            context = best_bug.get('context', '')
            if context:
                return f"Similar to historical bug: {best_bug.get('title', '')}. Context: {context}"
            else:
                return f"Similar to historical bug: {best_bug.get('title', '')}."
        return "No similar historical bug found."

    def _is_covered_by_spec(self, bug_lower: str) -> bool:
        # Simple keyword check; can be replaced with semantic search
        return any(kw in self.specs_text.lower() or kw in self.product_docs_text.lower() for kw in bug_lower.split())

    def categorize_bugs_from_excel(self, excel_path: str, bug_col: str = None) -> List[Dict[str, str]]:
        if excel_path.lower().endswith('.csv'):
            df = pd.read_csv(excel_path)
        else:
            df = pd.read_excel(excel_path)

        if {'Bug ID', 'Title', 'Description'}.issubset(df.columns):
            results = []
            for _, row in df.iterrows():
                record = {
                    key: ("" if pd.isna(value) else str(value))
                    for key, value in row.to_dict().items()
                }
                analysis = self.analyze_bug_record(record)
                results.append({**record, **analysis})
            return results

        if not bug_col:
            for col in df.columns:
                if 'description' in col.lower() or col.lower() == 'bug_report':
                    bug_col = col
                    break
        if not bug_col:
            raise ValueError(f"No bug description column found. Columns: {df.columns.tolist()}")
        bug_reports = df[bug_col].astype(str).tolist()
        results = []
        for bug in bug_reports:
            cat = self.categorize_bug(bug)
            results.append({"bug_report": bug, **cat})
        return results
