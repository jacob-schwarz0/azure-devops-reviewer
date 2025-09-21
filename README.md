# Azure DevOps Pull Request Review Tool

A command-line tool that automates the review of Azure Logic App workflows by analysing Azure DevOps pull requests against established best practices using AI-powered analysis and historical comment insights.

## Overview

This tool provides a workflow for:

1. **Retrieving** pull request data and review comments from Azure DevOps
2. **Extracting** relevant code snippets from PR comments using AI and static analysis
3. **Storing** processed data in ChromaDB for efficient similarity-based querying
4. **Generating** comprehensive review reports combining static analysis, best practices validation, and historical PR insights

## Blog Article

Read the full story and technical details in the blog post: [Automating Code Reviews with AI: Building a RAG-Powered Logic Apps Review Tool](https://medium.com/@jacobschwarz00/automating-code-reviews-with-ai-building-a-rag-powered-logic-apps-review-tool-9545f92adc11)

## Architecture
```
azure-devops-reviewer/
├── devops_review_cli.py      # Main CLI interface and command orchestration
├── config.py                 # Centralised configuration management
├── utils.py                  # Common utilities and helper functions
├── azure_pr_service.py       # Azure DevOps API integration
├── code_extractor.py         # AI-powered code snippet extraction
├── chromadb_service.py       # ChromaDB operations and querying
├── review_generator.py       # AI-powered review report generation
├── .env.example              # Environment configuration
├── requirements.txt          # Python dependencies
├── reference/
│   └── best_practices.md     # Logic App best practices document
└── input/                    # Files to review
    ├── workflow.json
    ├── parameters.json
    └── connections.json
```

## Features

- **Modular Design**: Clean separation of concerns with dedicated service classes
- **Centralised Configuration**: Single source of truth for all settings and paths
- **Comprehensive Error Handling**: Consistent logging and error management across all modules
- **Automated PR Data Retrieval**: Fetches all pull requests, iterations, threads, and associated files
- **Intelligent Code Extraction**: Uses Azure OpenAI to identify relevant code snippets from review comments
- **Historical Context Analysis**: Leverages ChromaDB for similarity-based querying of past reviews
- **Static Best Practice Validation**: Automatically checks workflows against predefined standards
- **AI-Powered Review Generation**: Creates professional, actionable review reports
- **Enterprise Ready**: Structured for team development, testing, and CI/CD integration

## Installation

### Prerequisites

- Python 3.8 or higher
- Azure DevOps access with appropriate permissions
- Azure OpenAI service access

### Setup

1. Clone or download the project files:
```bash
git clone <repository-url>
cd azure-devops-reviewer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create your environment configuration:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Configure your `.env` file:
```env
# Azure DevOps Configuration
AZURE_DEVOPS_ORG=your-organization-name
AZURE_DEVOPS_PROJECT=your-project-name
AZURE_DEVOPS_REPO_ID=your-repository-id
AZURE_DEVOPS_PAT=your-personal-access-token

# Azure OpenAI Configuration
ENDPOINT_URL=https://your-openai-instance.openai.azure.com/
DEPLOYMENT_NAME=your-gpt-deployment-name
AZURE_OPENAI_API_KEY=your-azure-openai-api-key
AZURE_OPENAI_API_VERSION=2025-01-01-preview

# Opt out of Chroma Telemetry
ANONYMIZED_TELEMETRY=False
```

5. Set up the reference directory:
```bash
mkdir -p reference input
# Place your best_practices.md file in reference/ (a high-level basic example is included that can be configured inline with organisational policies and best practices)
```

### Finding Your Repository ID

Use the Azure DevOps REST API:
```bash
curl -u :<PAT> "https://dev.azure.com/<organization>/<project>/_apis/git/repositories?api-version=7.1-preview.1"
```

## Usage

### Command Line Interface

```bash
python3 devops_review_cli.py <command> [options]
```

### Available Commands

#### `retrieve-pull-requests`
Retrieves all pull request data from Azure DevOps.

```bash
python3 devops_review_cli.py retrieve-pull-requests [--org ORG] [--project PROJECT] [--repo-id REPO_ID] [--pat PAT]
```

**Output**: `output/data.json`

**Options**:
- `--org`: Override Azure DevOps organization
- `--project`: Override project name
- `--repo-id`: Override repository ID
- `--pat`: Override personal access token

#### `extract-code`
Extracts code snippets from PR review comments.

```bash
python3 devops_review_cli.py extract-code
```

**Input**: `output/data.json`
**Output**: `output/data_code.json`

#### `update-chromadb`
Updates the ChromaDB vector database with processed PR data.

```bash
python3 devops_review_cli.py update-chromadb
```

**Input**: `output/data_code.json`
**Output**: ChromaDB collection in `chroma_db/`

#### `generate-review`
Generates comprehensive review reports for files in the input directory.

```bash
python3 devops_review_cli.py generate-review
```

**Input**: Files in `input/` directory, ChromaDB data, `reference/best_practices.md`
**Output**: `output/consolidated_review_report.md`

#### `reset`
Safely removes all generated data after user confirmation.

```bash
python3 devops_review_cli.py reset
```

**Action**: Clears `chroma_db/`, `downloaded_files/`, and `output/` directories

### Workflow Examples

#### Initial Setup (First Time)
```bash
# Step 1: Retrieve historical PR data
python3 devops_review_cli.py retrieve-pull-requests

# Step 2: Extract code snippets
python3 devops_review_cli.py extract-code

# Step 3: Build ChromaDB with historical context
python3 devops_review_cli.py update-chromadb

# Step 4: Generate sample review (optional)
python3 devops_review_cli.py generate-review
```


## Module Documentation

### Core Modules

#### `config.py` - Configuration Management
- Centralised configuration singleton
- Environment variable validation
- Path management for all directories and files
- Settings for processing limits and target files

#### `utils.py` - Common Utilities
- Consistent logging setup across all modules
- JSON file I/O operations with error handling
- Directory reset functionality with safety confirmations
- Shared utility functions

#### `azure_pr_service.py` - Azure DevOps Integration
- **Class**: `AzurePRService`
- Handles all Azure DevOps REST API interactions
- Retrieves pull requests, iterations, and review threads
- Downloads and caches files from specific commits
- Manages authentication and request handling

#### `code_extractor.py` - Code Extraction Service
- **Class**: `CodeExtractor`
- Extracts relevant code snippets from PR review comments
- Uses static line marker analysis when available
- Falls back to Azure OpenAI for intelligent code identification
- Handles JSON formatting and validation

#### `chromadb_service.py` - Vector Database Operations
- **Class**: `ChromaDBService`
- Manages ChromaDB collection operations
- Stores and queries PR comment embeddings
- Provides similarity-based historical comment retrieval
- Handles database initialization and updates

#### `review_generator.py` - AI Review Generation
- **Class**: `ReviewGenerator`
- Performs static best practice validation
- Queries historical context from ChromaDB
- Generates comprehensive AI-powered review reports
- Combines multiple analysis sources into actionable feedback

#### `devops_review_cli.py` - Command Line Interface
- Main entry point for all operations
- Argument parsing and command routing
- Environment variable override handling
- Orchestrates workflow execution


#### Regular Review Process
```bash
# 1. Place your Logic App files in input/
cp my-workflow.json input/workflow.json
cp my-parameters.json input/parameters.json
cp my-connections.json input/connections.json

# 2. Generate review report
python3 devops_review_cli.py generate-review

# 3. Review the output
cat output/consolidated_review_report.md
```

#### Updating Historical Data
```bash
# Refresh with latest PRs and update database
python3 devops_review_cli.py retrieve-pull-requests
python3 devops_review_cli.py extract-code
python3 devops_review_cli.py update-chromadb
```

## File Structure

### Input Files
Place these in the `input/` directory for review:
- `workflow.json` - Logic App workflow definition
- `parameters.json` - Logic App parameters
- `connections.json` - Logic App connections configuration

### Output Files
- `output/data.json` - Raw PR data from Azure DevOps
- `output/data_code.json` - PR data with extracted code snippets
- `output/consolidated_review_report.md` - Comprehensive review report

### Reference Files
- `reference/best_practices.md` - Your Logic App best practices document

### Generated Directories
- `chroma_db/` - ChromaDB vector database storage
- `downloaded_files/` - Cached files from Azure DevOps commits

## Configuration Reference

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `AZURE_DEVOPS_ORG` | Azure DevOps organization name | Yes |
| `AZURE_DEVOPS_PROJECT` | Project name | Yes |
| `AZURE_DEVOPS_REPO_ID` | Repository ID | Yes |
| `AZURE_DEVOPS_PAT` | Personal Access Token | Yes |
| `ENDPOINT_URL` | Azure OpenAI endpoint URL | Yes |
| `DEPLOYMENT_NAME` | OpenAI model deployment name | Yes |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | Yes |
| `AZURE_OPENAI_API_VERSION` | API version (optional) | No |

### Configurable Settings

Located in `config.py`:

```python
# Processing limits
MAX_LINES_FOR_AI = 1000          # Maximum file size for AI processing
SIMILARITY_THRESHOLD = 0.75       # ChromaDB similarity threshold

# Target files for processing
TARGET_FILES = {"workflow.json", "parameters.json", "connections.json"}

# ChromaDB collection name
COLLECTION_NAME = "pr_code_comments"
```
