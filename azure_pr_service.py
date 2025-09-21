"""Azure DevOps Pull Request service."""
import requests
from pathlib import Path
from typing import List, Dict, Union, Optional
from utils import setup_logging, save_json_file
from config import config

class AzurePRService:
    """Service for retrieving Azure DevOps pull requests and related data."""
    
    def __init__(self):
        self.logger = setup_logging(self.__class__.__name__)
        self.download_cache = {}
        config.validate_azure_devops_config()
        
        devops_config = config.azure_devops
        self.base_url = f"https://dev.azure.com/{devops_config['org']}/{devops_config['project']}/_apis/git/repositories/{devops_config['repo_id']}"
        self.pat = devops_config['pat']
    
    def _make_request(self, url: str, params: Dict = None) -> Optional[Dict]:
        """Make authenticated request to Azure DevOps API."""
        try:
            response = requests.get(url, auth=("", self.pat), params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed for {url}: {e}")
            return None
    
    def get_all_pull_requests(self) -> List[Dict]:
        """Retrieve all pull requests from the repository."""
        url = f"{self.base_url}/pullRequests?searchCriteria.status=all&api-version=7.1-preview.1"
        pull_requests = []
        
        while url:
            data = self._make_request(url)
            if not data:
                break
            pull_requests.extend(data.get("value", []))
            url = data.get("nextLink")
        
        self.logger.info(f"Retrieved {len(pull_requests)} pull requests")
        return pull_requests
    
    def get_pr_threads(self, pr_id: int) -> List[Dict]:
        """Get discussion threads for a pull request."""
        url = f"{self.base_url}/pullRequests/{pr_id}/threads?api-version=7.1-preview.1"
        data = self._make_request(url)
        return data.get("value", []) if data else []
    
    def get_pr_iterations(self, pr_id: int) -> Dict:
        """Get iterations for a pull request."""
        url = f"{self.base_url}/pullRequests/{pr_id}/iterations?api-version=7.1-preview.1"
        data = self._make_request(url)
        if not data:
            return {}
        
        return {
            iteration.get("id"): {
                "sourceRefCommit": iteration.get("sourceRefCommit", {}).get("commitId"),
                "targetRefCommit": iteration.get("targetRefCommit", {}).get("commitId"),
            }
            for iteration in data.get("value", [])
        }
    
    def download_file_from_commit(self, file_path: str, commit_id: str) -> Optional[Path]:
        """Download a file from a specific commit."""
        cache_key = (commit_id, file_path)
        if cache_key in self.download_cache:
            return self.download_cache[cache_key]
        
        commit_folder = config.CACHE_DIR / commit_id
        commit_folder.mkdir(exist_ok=True, parents=True)
        
        safe_file_path = commit_folder / file_path.lstrip("/")
        safe_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        url = (
            f"{self.base_url}/items"
            f"?path={file_path}"
            f"&versionDescriptor.version={commit_id}"
            f"&versionDescriptor.versionType=commit"
            f"&api-version=7.1-preview.1"
        )
        
        try:
            response = requests.get(url, auth=("", self.pat))
            response.raise_for_status()
            
            with open(safe_file_path, "w", encoding="utf-8") as file:
                file.write(response.text)
            
            self.logger.info(f"Downloaded file: {safe_file_path}")
            self.download_cache[cache_key] = safe_file_path
            return safe_file_path
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to download {file_path} from commit {commit_id}: {e}")
            return None
    
    def process_pull_request(self, pr: Dict) -> Dict:
        """Process a single pull request and extract all relevant data."""
        pr_id = pr.get("pullRequestId")
        
        pr_record = {
            "prId": pr_id,
            "prTitle": pr.get("title"),
            "prStatus": pr.get("status"),
            "prDescription": pr.get("description"),
            "prProject": pr.get("repository", {}).get("name"),
            "prSourceBranch": pr.get("sourceRefName"),
            "prTargetBranch": pr.get("targetRefName"),
            "iterations": self.get_pr_iterations(pr_id),
            "threads": []
        }
        
        threads = self.get_pr_threads(pr_id)
        for thread in threads:
            if thread.get("isDeleted"):
                continue
            
            thread_record = self._process_thread(thread, pr_record["iterations"])
            pr_record["threads"].append(thread_record)
        
        return pr_record
    
    def _process_thread(self, thread: Dict, iterations: Dict) -> Dict:
        """Process a single thread and download associated files if needed."""
        thread_record = {
            "threadId": thread.get("id"),
            "threadStatus": thread.get("status"),
            "commentType": thread.get("comments", [{}])[0].get("commentType"),
            "comments": [c.get("content") for c in thread.get("comments", [])],
            "context": thread.get("threadContext"),
        }
        
        context = thread_record.get("context")
        if not context:
            return thread_record
        
        file_path = context.get("filePath")
        if not file_path:
            return thread_record
        
        thread_record["file"] = file_path
        
        # Try to download the file from the appropriate commit
        iteration_context = thread.get("pullRequestThreadContext", {}).get("iterationContext", {})
        iteration_id = (iteration_context.get("secondComparingIteration") or 
                       iteration_context.get("firstComparingIteration"))
        
        if iteration_id and iteration_id in iterations:
            commits = iterations[iteration_id]
            commit_id = (commits.get("targetRefCommit") if thread_record["commentType"] == "oldDeletedCode"
                        else commits.get("sourceRefCommit"))
            
            if commit_id:
                local_path = self.download_file_from_commit(file_path, commit_id)
                if local_path:
                    thread_record["localFilePath"] = str(local_path)
                    thread_record["fileRetrievedFromCommit"] = commit_id
                else:
                    thread_record["errorDownloadingFile"] = True
        
        return thread_record
    
    def retrieve_all_pull_requests(self) -> bool:
        """Main method to retrieve and process all pull requests."""
        try:
            pull_requests = self.get_all_pull_requests()
            processed_prs = [self.process_pull_request(pr) for pr in pull_requests]
            return save_json_file(processed_prs, config.DATA_FILE)
        except Exception as e:
            self.logger.error(f"Failed to retrieve pull requests: {e}")
            return False

def main():
    """Entry point for standalone execution."""
    service = AzurePRService()
    success = service.retrieve_all_pull_requests()
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())