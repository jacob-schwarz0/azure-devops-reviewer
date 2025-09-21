"""ChromaDB service for storing and querying PR data."""
import json
from pathlib import Path
from typing import List, Dict, Optional
import chromadb
from utils import setup_logging, load_json_file
from config import config

class ChromaDBService:
    """Service for managing ChromaDB operations."""
    
    def __init__(self):
        self.logger = setup_logging(self.__class__.__name__)
        self.client = None
        self.collection = None
        self.entries_added = 0
        self.entries_updated = 0
    
    def initialise(self) -> bool:
        """initialise ChromaDB client and collection."""
        try:
            self.client = chromadb.PersistentClient(path=str(config.CHROMA_DB_PATH))
            self.collection = self.client.get_or_create_collection(name=config.COLLECTION_NAME)
            self.logger.info(f"ChromaDB initialised at {config.CHROMA_DB_PATH}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialise ChromaDB: {e}")
            return False
    
    def get_existing_ids(self) -> set:
        """Get set of existing document IDs in the collection."""
        try:
            existing_data = self.collection.get()
            existing_ids = set(existing_data.get("ids", []))
            self.logger.info(f"Found {len(existing_ids)} existing entries in collection")
            return existing_ids
        except Exception as e:
            self.logger.warning(f"Could not fetch existing IDs: {e}")
            return set()
    
    def upsert_thread_data(self, pr_data: List[Dict], existing_ids: set) -> None:
        """Process and upsert thread data into ChromaDB."""
        for pr in pr_data:
            pr_id = pr.get("prId")
            pr_title = pr.get("prTitle", "")
            
            for thread in pr.get("threads", []):
                thread_id = thread.get("threadId")
                comments = thread.get("comments", [])
                code_snippet = thread.get("codeSnippet")
                
                # Skip threads without code snippets or comments
                if not code_snippet or not comments:
                    continue
                
                # Format comments for storage
                formatted_comments = [f"Primary comment: {comments[0]}"]
                if len(comments) > 1:
                    formatted_comments.extend([
                        f"Comment response {idx}: {reply}" 
                        for idx, reply in enumerate(comments[1:], start=1)
                    ])
                
                comments_text = ", ".join(formatted_comments)
                combined_text = f"{code_snippet.strip()}\n\n{comments_text}"
                
                # Extract file information
                file_path = thread.get("file", "")
                file_name = Path(file_path).name if file_path else ""
                file_ext = Path(file_path).suffix if file_path else ""
                
                metadata = {
                    "file_name": file_name,
                    "file_extension": file_ext,
                    "comment_text": comments_text,
                    "pr_id": pr_id,
                    "pr_title": pr_title
                }
                
                doc_id = f"{pr_id}_{thread_id}"
                
                try:
                    self.collection.upsert(
                        ids=[doc_id],
                        documents=[combined_text],
                        metadatas=[metadata]
                    )
                    
                    if doc_id in existing_ids:
                        self.entries_updated += 1
                        self.logger.debug(f"Updated entry: {doc_id}")
                    else:
                        self.entries_added += 1
                        self.logger.debug(f"Added new entry: {doc_id}")
                        
                except Exception as e:
                    self.logger.error(f"Failed to upsert entry {doc_id}: {e}")
    
    def query_similar_comments(self, search_text: str, file_name: str, n_results: int = 3) -> List[Dict]:
        """Query ChromaDB for similar comments."""
        if not search_text or not self.collection:
            return []
        
        try:
            results = self.collection.query(
                query_texts=[search_text],
                n_results=n_results,
                where={"file_name": file_name} if file_name else None
            )
            
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            
            return [
                {"comment": doc, "metadata": meta}
                for doc, meta in zip(docs, metas)
                if doc
            ]
            
        except Exception as e:
            self.logger.error(f"ChromaDB query failed for '{search_text}': {e}")
            return []
    
    def update_from_pull_requests(self) -> bool:
        """Update ChromaDB with data from pull requests file."""
        if not self.initialise():
            return False
        
        if not config.DATA_CODE_FILE.exists():
            self.logger.error(f"Data file not found: {config.DATA_CODE_FILE}")
            return False
        
        data = load_json_file(config.DATA_CODE_FILE)
        if not data:
            return False
        
        existing_ids = self.get_existing_ids()
        self.upsert_thread_data(data, existing_ids)
        
        self.logger.info(
            f"ChromaDB update complete: {self.entries_added} new entries, "
            f"{self.entries_updated} updated entries"
        )
        return True

def main():
    """Entry point for standalone execution."""
    service = ChromaDBService()
    success = service.update_from_pull_requests()
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())