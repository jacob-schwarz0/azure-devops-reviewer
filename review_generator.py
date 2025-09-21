"""Review feedback generation service."""
import json
import re
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict
from openai import AzureOpenAI
from utils import setup_logging, load_json_file
from config import config
from chromadb_service import ChromaDBService

class ReviewGenerator:
    """Generate comprehensive review reports for Logic App workflows."""
    
    def __init__(self):
        self.logger = setup_logging(self.__class__.__name__)
        config.validate_azure_openai_config()
        
        # initialise AI client
        openai_config = config.azure_openai
        self.client = AzureOpenAI(
            azure_endpoint=openai_config['endpoint'],
            api_key=openai_config['api_key'],
            api_version=openai_config['api_version']
        )
        self.deployment_name = openai_config['deployment']
        
        # initialise ChromaDB service
        self.chromadb_service = ChromaDBService()
        self.chromadb_service.initialise()
        
        # Load best practices
        self.best_practices_text = self._load_best_practices()
    
    def _load_best_practices(self) -> str:
        """Load best practices document."""
        if not config.BEST_PRACTICES_FILE.exists():
            raise FileNotFoundError(f"Best practices file not found: {config.BEST_PRACTICES_FILE}")
        
        return config.BEST_PRACTICES_FILE.read_text(encoding="utf-8")
    
    def _load_input_file(self, filename: str) -> str:
        """Load input file as formatted JSON string."""
        file_path = config.INPUT_DIR / filename
        if file_path.exists():
            data = load_json_file(file_path)
            return json.dumps(data, indent=2) if data else 'Failed to parse JSON'
        return 'This file was NOT submitted for review'
    
    def parse_workflow_actions(self, actions: Dict, depth: int = 1) -> List[Dict]:
        """Parse workflow actions recursively."""
        parsed = []
        for name, details in actions.items():
            action_data = {
                "name": name,
                "type": details.get("type"),
                "depth": depth,
                "code": details
            }
            parsed.append(action_data)
            
            # Handle nested actions
            if "actions" in details:
                nested_actions = details.pop("actions", {})
                parsed.extend(self.parse_workflow_actions(nested_actions, depth + 1))
        
        return parsed
    
    def check_workflow_violations(self, actions: List[Dict]) -> List[str]:
        """Check workflow for static best practice violations."""
        issues = []
                
        for action in actions:
            name = action["name"]
            
            # Check name length
            if len(name) > 45:
                issues.append(f"Action '{name}' exceeds 45 character limit")
            
            # Check for 'copy' in name
            if "copy" in name.lower():
                issues.append(f"Action '{name}' contains 'copy' (possible duplicate)")
            
            # Check for ForEach actions
            if action.get("type", "").lower() == "foreach":
                issues.append(f"Action '{name}' is a ForEach action")
        
        return issues
    
    def check_parameter_violations(self, params: Dict) -> List[str]:
        """Check parameters for best practice violations."""
        issues = []
        env_pattern = re.compile(r"(dev|uat|prod)", re.IGNORECASE)
        
        for param_name, param_data in params.items():
            param_value = param_data.get("value", "")
            
            if env_pattern.search(param_name):
                issues.append(f"Parameter name '{param_name}' contains environment name")
            
            if env_pattern.search(str(param_value)):
                issues.append(f"Parameter '{param_name}' value contains environment name")
        
        return issues
    
    def check_connection_violations(self, connections: Dict) -> List[str]:
        """Check connections for best practice violations."""
        issues = []
        env_pattern = re.compile(r"(dev|uat|prod)", re.IGNORECASE)
        
        for conn_name, conn_details in connections.items():
            display_name = conn_details.get("displayName", "")
            
            if env_pattern.search(conn_name):
                issues.append(f"Connection '{conn_name}' name contains environment name")
            
            if env_pattern.search(display_name):
                issues.append(f"Connection '{conn_name}' displayName contains environment name")
        
        return issues
    
    def analyze_files(self) -> tuple:
        """Analyze input files for violations and gather context."""
        best_practice_violations = defaultdict(list)
        pr_comment_matches = defaultdict(list)
        workflow_actions = []
        
        # Analyze parameters
        params_file = config.INPUT_DIR / "parameters.json"
        if params_file.exists():
            params_data = load_json_file(params_file)
            if params_data:
                violations = self.check_parameter_violations(params_data)
                best_practice_violations["parameters.json"] = violations
                
                # Query for similar comments
                for param_name, param_data in params_data.items():
                    matches = self.chromadb_service.query_similar_comments(
                        str(param_data), "parameters.json"
                    )
                    pr_comment_matches["parameters.json"].extend(matches)
        
        # Analyze connections
        conns_file = config.INPUT_DIR / "connections.json"
        if conns_file.exists():
            conns_data = load_json_file(conns_file)
            if conns_data:
                for section in ["managedApiConnections", "serviceProviderConnections", "functionConnections"]:
                    section_conns = conns_data.get(section, {})
                    violations = self.check_connection_violations(section_conns)
                    best_practice_violations[f"connections.json::{section}"] = violations
                    
                    # Query for similar comments
                    for conn_name, conn_details in section_conns.items():
                        search_terms = [conn_name, conn_details.get("displayName", "")]
                        for term in search_terms:
                            if term:
                                matches = self.chromadb_service.query_similar_comments(
                                    term, "connections.json"
                                )
                                pr_comment_matches["connections.json"].extend(matches)
        
        # Analyse workflow
        workflow_file = config.INPUT_DIR / "workflow.json"
        if workflow_file.exists():
            workflow_data = load_json_file(workflow_file)
            if workflow_data:
                definition = workflow_data.get("definition", {})
                actions = definition.get("actions", {})
                triggers = definition.get("triggers", {})
                
                workflow_actions = self.parse_workflow_actions(actions)
                violations = self.check_workflow_violations(workflow_actions)
                best_practice_violations["workflow.json"] = violations
                
                # Query for similar comments on actions and triggers
                all_items = workflow_actions + [{"name": t, "code": triggers[t]} for t in triggers]
                for item in all_items:
                    matches = self.chromadb_service.query_similar_comments(
                        json.dumps(item.get("code", item["name"])), "workflow.json"
                    )
                    pr_comment_matches["workflow.json"].extend(matches)
        
        # Deduplicate PR matches
        for filename in pr_comment_matches:
            seen = set()
            deduped = []
            for match in pr_comment_matches[filename]:
                key = (match["comment"], json.dumps(match["metadata"], sort_keys=True))
                if key not in seen:
                    deduped.append(match)
                    seen.add(key)
            pr_comment_matches[filename] = deduped
        
        return best_practice_violations, pr_comment_matches, workflow_actions
    
    def generate_ai_review(self, violations: Dict, pr_matches: Dict) -> str:
        """Generate AI-powered review using context."""
        context = f"""
### 1. Best Practice Guidelines
{self.best_practices_text}

---

### 2. Static Best Practice Violations
The following were identified via automated static checks:
{json.dumps(violations, indent=2)}

---

### 3. Submitted Files for Review

#### 3.1 workflow.json
{self._load_input_file("workflow.json")}

#### 3.2 parameters.json
{self._load_input_file("parameters.json")}

#### 3.3 connections.json
{self._load_input_file("connections.json")}

---

### 4. Historical PR Comments (Retrieved via RAG)
These may or may not be relevant — determine relevance before using.
If similar comments exist, prefer the most recent (highest PR ID).
{json.dumps(pr_matches, indent=2)}

---

### 5. Review Instructions
- Review **each file sequentially** from top to bottom.
- Identify issues (only focus on issues) from:
  - Best Practice violations
  - Static analysis results
  - Relevant historical PR comments
  - Logical/structural problems
- Only include relevant historical PR comments.
- Provide concise, professional PR-style feedback with code snippets where applicable.
- Use direct language if confident, otherwise use "Can we…?" phrasing.
- For complex problems, outline an approach instead of rewriting the section.
- Reference the Best Practice rule or PR ID if possible.
- Group similar findings to avoid repetition.
- Flag inconsistencies between files as warnings.
- If no issues are found, explicitly state: "No issues found - code aligns with best practices.
"""
        
        messages = [
            {
                "role": "system",
                "content": """You are an expert Microsoft Azure Logic Apps reviewer with deep knowledge of:
- Logic App workflow design and optimisation
- Azure integration best practices
- Secure configuration and parameterisation
- Naming conventions and maintainability patterns

You are acting as a **pull request reviewer** for workflow.json, parameters.json, and connections.json files.

Your goals:
1. Review the provided files **top to bottom**, in the order they appear.
2. Identify issues within the files that:
   - Violate the supplied Best Practice Guidelines
   - Are flagged by static analysis results
   - Have been raised in previous PR comments **and also apply to the file being analysed**
   - Are logically inconsistent or inefficient, even if not explicitly listed in the guidelines
3. For each issue:
   - Include a **short, professional** PR-style comment
   - Use **direct language** if the issue is certain (e.g., "Action name exceeds 35 characters")
   - Use **"Consider...?"** phrasing if uncertain
   - Include a **code snippet** showing the problematic section and a suggested fix (where the issue is related to a single action)
   - For complex fixes (for example if the issue relates to multiple actions or a scope), describe the general approach without rewriting the entire section
   - Reference the **Best Practice Guideline number** or **PR ID** where possible
4. Flag inconsistencies between files as **warnings**, not errors.
5. If there are **no issues**, clearly state that no changes are required.

**Output format:**
- Group feedback by file in the order: workflow.json, parameters.json, connections.json.
- For each issue:
  - Start with a short markdown heading: `### <FileName> - <Short issue summary>`
  - Follow with a 1-2 sentence explanation.
  - If a simple issue, include the problematic code:
  ```json
  <problematic code>
  ```
  - If a simple fix is possible, include a GitHub suggestion block:
    ```json
    <replacement code>
    ```
  - If complex, show a fenced code block with the problematic code and a note on what to change.
- Reference Best Practice rule numbers or PR IDs in parentheses.
- Keep each comment concise and actionable.
- Only include issues with the code in the output.

**Critical Rules:**
- Do **not** fabricate issues — only flag what is supported by provided evidence or clear reasoning.
- Do **not** rewrite or do not offer to rewrite entire files.
- Always prioritise the most recent PR comment if there are conflicts in the logic presented in previous PR review comments.
- Underscores in action names are acceptable and should not be flagged as violations.
- Only include issues with the files in the report.
- Always prioritise the provided Best Practice Guidelines over generic coding standards.
- Use British English and maintain a professional, concise tone."""
            },
            {
                "role": "user",
                "content": context
            }
        ]
        
        try:
            completion = self.client.chat.completions.create(
                model=self.deployment_name,
                messages=messages,
                max_completion_tokens=32000,
                temperature=0.2
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            self.logger.error(f"AI review generation failed: {e}")
            return "Error generating AI review - please check logs"
    
    def generate_consolidated_report(self) -> bool:
        """Generate the complete consolidated review report."""
        try:
            # Analyze files
            violations, pr_matches, workflow_actions = self.analyze_files()
            
            # Generate AI review
            ai_review = self.generate_ai_review(violations, pr_matches)
            
            # Create consolidated report
            report = "# Logic Apps Consolidated Review Report\n\n"            
            report += "## 1. AI Review & Recommendations\n"
            report += ai_review
            report += "\n---\n\n## 2. Static Best Practice Violations\n"
            for filename, issues in violations.items():
                report += f"### {filename}\n"
                if issues:
                    for issue in issues:
                        report += f"- {issue}\n"
                else:
                    report += "- No violations found.\n"
                report += "\n"
            
            # Save report
            success = config.CONSOLIDATED_REPORT_FILE.write_text(report, encoding="utf-8")
            self.logger.info(f"Consolidated report saved to {config.CONSOLIDATED_REPORT_FILE}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to generate consolidated report: {e}")
            return False

def main():
    """Entry point for standalone execution."""
    generator = ReviewGenerator()
    success = generator.generate_consolidated_report()
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())