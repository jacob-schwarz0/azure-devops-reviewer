"""Centralized configuration management."""
import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application configuration singleton."""
    
    def __init__(self):
        # Directories
        self.CACHE_DIR = Path("downloaded_files")
        self.OUTPUT_DIR = Path("output")
        self.INPUT_DIR = Path("input")
        self.CHROMA_DB_PATH = Path("chroma_db")
        self.REFERENCE_DIR = Path("reference")
        
        # Ensure directories exist
        for directory in [self.CACHE_DIR, self.OUTPUT_DIR, self.INPUT_DIR]:
            directory.mkdir(exist_ok=True)
        
        # File paths
        self.DATA_FILE = self.OUTPUT_DIR / "data.json"
        self.DATA_CODE_FILE = self.OUTPUT_DIR / "data_code.json"
        self.BEST_PRACTICES_FILE = self.REFERENCE_DIR / "best_practices.md"
        self.CONSOLIDATED_REPORT_FILE = self.OUTPUT_DIR / "consolidated_review_report.md"
        
        # Azure DevOps settings
        self.azure_devops = self._get_azure_devops_config()
        
        # Azure OpenAI settings
        self.azure_openai = self._get_azure_openai_config()
        
        # ChromaDB settings
        self.COLLECTION_NAME = "pr_code_comments"
        
        # Processing settings
        self.MAX_LINES_FOR_AI = 1000
        self.SIMILARITY_THRESHOLD = 0.75
        self.TARGET_FILES = {"workflow.json", "parameters.json", "connections.json"}
        
        # Reset directories
        self.RESET_DIRS = ["chroma_db", "downloaded_files", "output"]
    
    def _get_azure_devops_config(self) -> Dict[str, str]:
        """Get Azure DevOps configuration from environment."""
        config = {
            'org': os.environ.get("AZURE_DEVOPS_ORG"),
            'project': os.environ.get("AZURE_DEVOPS_PROJECT"),
            'repo_id': os.environ.get("AZURE_DEVOPS_REPO_ID"),
            'pat': os.environ.get("AZURE_DEVOPS_PAT")
        }
        return config
    
    def _get_azure_openai_config(self) -> Dict[str, str]:
        """Get Azure OpenAI configuration from environment."""
        return {
            'endpoint': os.environ.get("ENDPOINT_URL"),
            'deployment': os.environ.get("DEPLOYMENT_NAME"),
            'api_key': os.environ.get("AZURE_OPENAI_API_KEY"),
            'api_version': os.environ.get("AZURE_OPENAI_API_VERSION", "2025-01-01-preview")
        }
    
    def validate_azure_devops_config(self) -> None:
        """Validate that all required Azure DevOps settings are present."""
        missing = [k for k, v in self.azure_devops.items() if not v]
        if missing:
            raise ValueError(f"Missing Azure DevOps environment variables: {missing}")
    
    def validate_azure_openai_config(self) -> None:
        """Validate that all required Azure OpenAI settings are present."""
        required = ['endpoint', 'deployment', 'api_key']
        missing = [k for k in required if not self.azure_openai.get(k)]
        if missing:
            raise ValueError(f"Missing Azure OpenAI environment variables: {missing}")

# Global config instance
config = Config()