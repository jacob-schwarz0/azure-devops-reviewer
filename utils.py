"""Common utility functions."""
import json
import logging
import shutil
from pathlib import Path
from typing import Dict, List, Union, Any

def setup_logging(name: str = None) -> logging.Logger:
    """Setup consistent logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        force=True  # Override any existing configuration
    )
    return logging.getLogger(name or __name__)

def load_json_file(filepath: Path) -> Union[Dict, List, None]:
    """Load JSON file with error handling."""
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        logging.error(f"File not found: {filepath}")
        return None
    except json.JSONDecodeError as e:
        logging.error(f"Failed to parse JSON from {filepath}: {e}")
        return None
    except Exception as e:
        logging.error(f"Failed to load {filepath}: {e}")
        return None

def save_json_file(data: Any, filepath: Path) -> bool:
    """Save data to JSON file with error handling."""
    try:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        logging.info(f"Data saved to {filepath}")
        return True
    except Exception as e:
        logging.error(f"Failed to save data to {filepath}: {e}")
        return False

def reset_directories(directories: List[str]) -> bool:
    """Reset specified directories after user confirmation."""
    print("\nWARNING: This operation will PERMANENTLY DELETE all data in the following directories:")
    for dir_name in directories:
        print(f"  - {dir_name}")
    
    confirm = input("Are you absolutely sure you want to continue? Type 'YES' to confirm: ")
    if confirm.strip().upper() != "YES":
        print("Aborted reset. No data was deleted.")
        return False
    
    success = True
    for dir_name in directories:
        path = Path(dir_name)
        if path.exists():
            try:
                if path.is_dir():
                    for child in path.iterdir():
                        if child.is_file() or child.is_symlink():
                            child.unlink()
                        elif child.is_dir():
                            shutil.rmtree(child)
                    logging.info(f"Cleared contents of directory: {path}")
                else:
                    path.unlink()
                    logging.info(f"Deleted file: {path}")
            except Exception as e:
                logging.error(f"Failed to delete contents in {path}: {e}")
                success = False
        else:
            logging.info(f"{path} does not exist, nothing to delete.")
    
    return success