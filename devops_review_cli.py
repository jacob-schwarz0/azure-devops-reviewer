"""Azure DevOps PR Review CLI - Main entry point."""
import argparse
import os
from utils import setup_logging, reset_directories
from config import config
from azure_pr_service import AzurePRService
from code_extractor import CodeExtractor
from chromadb_service import ChromaDBService
from review_generator import ReviewGenerator

def main():
    # Disable HuggingFace tokenizers parallelism warning
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    
    logger = setup_logging("CLI")
    
    parser = argparse.ArgumentParser(
        description="Azure DevOps PR Review CLI - Automated workflow review tool"
    )
    subparsers = parser.add_subparsers(dest="command", required=True, help="Available commands")
    
    # Retrieve pull requests command
    retrieve_parser = subparsers.add_parser(
        "retrieve-pull-requests",
        help="Retrieve all pull requests from Azure DevOps"
    )
    retrieve_parser.add_argument("--org", help="Azure DevOps organization name")
    retrieve_parser.add_argument("--project", help="Azure DevOps project name")
    retrieve_parser.add_argument("--repo-id", help="Azure DevOps repository ID")
    retrieve_parser.add_argument("--pat", help="Azure DevOps personal access token")
    
    # Other commands
    subparsers.add_parser("extract-code", help="Extract code snippets from PR data")
    subparsers.add_parser("update-chromadb", help="Update ChromaDB with PR data")
    subparsers.add_parser("generate-review", help="Generate review report")
    subparsers.add_parser("reset", help="Reset all data directories")
    
    args = parser.parse_args()
    
    try:
        if args.command == "retrieve-pull-requests":
            # Set environment variables if provided
            if args.org:
                os.environ["AZURE_DEVOPS_ORG"] = args.org
            if args.project:
                os.environ["AZURE_DEVOPS_PROJECT"] = args.project
            if args.repo_id:
                os.environ["AZURE_DEVOPS_REPO_ID"] = args.repo_id
            if args.pat:
                os.environ["AZURE_DEVOPS_PAT"] = args.pat
            
            logger.info("Retrieving pull requests from Azure DevOps...")
            service = AzurePRService()
            success = service.retrieve_all_pull_requests()
            logger.info("Pull request retrieval completed" if success else "Pull request retrieval failed")
        
        elif args.command == "extract-code":
            logger.info("Extracting code snippets from PR data...")
            extractor = CodeExtractor()
            success = extractor.extract_code_from_pull_requests()
            logger.info("Code extraction completed" if success else "Code extraction failed")
        
        elif args.command == "update-chromadb":
            logger.info("Updating ChromaDB with PR data...")
            service = ChromaDBService()
            success = service.update_from_pull_requests()
            logger.info("ChromaDB update completed" if success else "ChromaDB update failed")
        
        elif args.command == "generate-review":
            logger.info("Generating review report...")
            generator = ReviewGenerator()
            success = generator.generate_consolidated_report()
            logger.info("Review generation completed" if success else "Review generation failed")
        
        elif args.command == "reset":
            logger.warning("Resetting data directories...")
            success = reset_directories(config.RESET_DIRS)
            logger.info("Reset completed" if success else "Reset aborted")
        
        else:
            parser.error(f"Unknown command: {args.command}")
            success = False
        
        return 0 if success else 1
        
    except Exception as e:
        logger.error(f"Command '{args.command}' failed: {e}")
        return 1

if __name__ == "__main__":
    exit(main())