"""Code extraction service for pull request comments."""
import json
from pathlib import Path
from typing import Union, Dict, List, Optional
from openai import AzureOpenAI
from utils import setup_logging, load_json_file, save_json_file
from config import config

class CodeExtractor:
    """Extract code snippets from pull request data using AI and static analysis."""
    
    def __init__(self):
        self.logger = setup_logging(self.__class__.__name__)
        config.validate_azure_openai_config()
        
        openai_config = config.azure_openai
        self.client = AzureOpenAI(
            azure_endpoint=openai_config['endpoint'],
            api_key=openai_config['api_key'],
            api_version=openai_config['api_version']
        )
        self.deployment_name = openai_config['deployment']
    
    def extract_snippet_with_line_markers(self, file_content: str, start_line: int, end_line: int) -> str:
        """Extract code snippet using line markers."""
        lines = file_content.splitlines()
        if start_line < 1 or end_line > len(lines) or start_line > end_line:
            return ""
        
        snippet_lines = lines[start_line - 1:end_line]
        return "\n".join(snippet_lines).strip()
    
    def ai_extract_code_snippet(self, file_content: str, comment: str) -> Optional[str]:
        """Use AI to extract relevant code snippet based on comment."""
        if file_content.count("\n") > config.MAX_LINES_FOR_AI:
            self.logger.warning("File too large for AI processing, skipping")
            return None
        
        messages = [
            {
                "role": "system",
                "content": "You are a code analysis assistant that extracts code snippets from files based on review comments."
            },
            {
                "role": "user",
                "content": f"""
Extract the exact code snippet that this review comment refers to.

Rules:
- Return only the relevant code snippet
- No explanations or additional text
- Must be syntactically valid and self-contained
- If unable to determine the relevant code, return exactly "-1"

File content:
{file_content}

Review comment:
{comment}

Return only the code snippet:
"""
            }
        ]
        
        try:
            completion = self.client.chat.completions.create(
                model=self.deployment_name,
                messages=messages,
                max_completion_tokens=4096,
                temperature=0.1
            )
            
            response = completion.choices[0].message.content.strip()
            return None if response == "-1" else response
            
        except Exception as e:
            self.logger.error(f"AI extraction failed: {e}")
            return None
    
    def process_thread(self, thread: Dict) -> None:
        """Process a single thread to extract code snippets."""
        local_file_path = thread.get("localFilePath")
        if not local_file_path:
            return
        
        file_path = Path(local_file_path)
        if not file_path.exists():
            self.logger.warning(f"File not found: {file_path}")
            return
        
        # Only process target files
        if file_path.name not in config.TARGET_FILES:
            return
        
        try:
            file_content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            self.logger.error(f"Failed to read file {file_path}: {e}")
            return
        
        snippet = None
        context = thread.get("context", {})
        
        # Try to extract using line markers first
        start = context.get("leftFileStart") or context.get("rightFileStart")
        end = context.get("leftFileEnd") or context.get("rightFileEnd")
        
        if start and end:
            start_line = start.get("line")
            end_line = end.get("line")
            if start_line and end_line:
                # For JSON files, try to parse and extract structured snippet
                try:
                    json_data = json.loads(file_content)
                    json_str = json.dumps(json_data, indent=2)
                    snippet = self.extract_snippet_with_line_markers(json_str, start_line, end_line)
                except json.JSONDecodeError:
                    # Fallback to plain text extraction
                    snippet = self.extract_snippet_with_line_markers(file_content, start_line, end_line)
        
        # If no line markers or extraction failed, try AI
        if not snippet:
            comments = "\n".join(thread.get("comments", []))
            snippet = self.ai_extract_code_snippet(file_content, comments)
        
        thread["codeSnippet"] = snippet
        if snippet:
            self.logger.info(f"Extracted snippet for thread {thread.get('threadId')}")
    
    def extract_code_from_pull_requests(self) -> bool:
        """Main method to extract code snippets from all pull request data."""
        if not config.DATA_FILE.exists():
            self.logger.error(f"Data file not found: {config.DATA_FILE}")
            return False
        
        data = load_json_file(config.DATA_FILE)
        if not data:
            return False
        
        total_threads = 0
        processed_threads = 0
        
        for pr in data:
            threads = pr.get("threads", [])
            total_threads += len(threads)
            
            for thread in threads:
                self.process_thread(thread)
                if thread.get("codeSnippet"):
                    processed_threads += 1
        
        self.logger.info(f"Processed {processed_threads}/{total_threads} threads with code snippets")
        return save_json_file(data, config.DATA_CODE_FILE)

def main():
    """Entry point for standalone execution."""
    extractor = CodeExtractor()
    success = extractor.extract_code_from_pull_requests()
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())