# Bug Classifier Agent Workflow

## Overview
This document describes the workflow for the Bug Classifier Agent, which categorizes bug reports using business requirements and product/functional specs.

## Folder Structure
- `specs/`: Business and functional specs (markdown)
- `product_specs/`: Product/technical specs (markdown)
- `bug_reports/`: Incoming bug reports (markdown)
- `agents/`: Agent code and workflow docs

## Bug Categorization Types
- **bug**: Defect in existing functionality
- **service request**: Request for support or information
- **new request**: Request for new feature or capability
- **change request**: Request to modify existing feature
- **not a bug**: Report does not indicate a defect

## Workflow Steps
1. **Ingest Bug Report**: Accept a bug report (title, description, context)
2. **Load Specs**: Read all markdown files from `specs/` and `product_specs/`
3. **Analyze & Match**: Use LLM or rules to match bug report to requirements/specs
4. **Categorize**: Assign a type based on match and context
5. **Validate**: Provide reasoning, related spec, confidence, and suggestions
6. **Output**: Return structured result: `{type, reason, related_spec, confidence, suggestions}`

## Example Output
```
{
  "type": "service request",
  "reason": "No defect found; user requests additional info.",
  "related_spec": null,
  "confidence": 0.95,
  "suggestions": ["Provide user documentation link."]
}
```

## Notes
- Agent should be extensible for new categories.
- All specs should be well-structured for parsing.
- Bug reports should follow the template in `bug_reports/README.md`.
