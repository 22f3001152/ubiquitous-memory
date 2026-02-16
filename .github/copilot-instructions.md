# Copilot Instructions for LinkedIn Reader Project

## Project Overview
This is a Python-based AI agent application that uses Azure OpenAI to power different types of agents. The project follows a modular architecture with agents that can perform various tasks like telling jokes, aggregating news, and analyzing content from web sources.

## Technology Stack
- **Python Version**: 3.14+
- **Package Manager**: uv (fast Python package manager)
- **Key Dependencies**:
  - OpenAI SDK (Azure OpenAI integration)
  - LangGraph & LangChain (AI orchestration)
  - Playwright (browser automation)
  - BeautifulSoup4 (HTML parsing)
  - Pydantic Settings (configuration management)
  - SQLite (data storage)

## Project Structure Standards

### Directory Organization
```
linkedin_reader/
├── agents/              # Agent implementations (modular, isolated)
│   ├── jokes/          # Example: Simple agent
│   └── analyzer/       # Example: Complex multi-step agent
├── core/               # Core infrastructure (settings, clients)
├── utilities/          # Shared utility functions
└── main.py            # Application entry point
```

### Module Standards

#### 1. **Agents Directory** (`agents/`)
- Each agent should be in its own subdirectory
- Agent modules should be self-contained and focused on a single responsibility
- Always include an `__init__.py` file
- Agent classes should accept a `client_factory` in their constructor
- Use descriptive names that indicate the agent's purpose

**Agent Class Pattern**:
```python
"""Brief description of what the agent does."""

from core.openai_client import AzureOpenAIClientFactory
from typing import List, Optional

class MyAgent:
    """Detailed description of the agent's functionality."""

    def __init__(self, client_factory: AzureOpenAIClientFactory):
        """Initialize the agent with required dependencies.

        Args:
            client_factory: Azure OpenAI client factory for API calls
        """
        self.client_factory = client_factory

    def main_action(self, context: str = "") -> str:
        """Primary method that performs the agent's main task.

        Args:
            context: Optional context for the operation

        Returns:
            str: Result of the operation
        """
        client = self.client_factory.get_client()
        deployment_name = self.client_factory.settings.azure_openai_deployment_name
        # Implementation here
```

#### 2. **Core Directory** (`core/`)
- Contains foundational infrastructure code
- **settings.py**: Configuration management using Pydantic Settings
  - All settings should be loaded from environment variables or `.env` file
  - Use `pydantic_settings.BaseSettings` for type-safe configuration
  - Include sensible defaults where appropriate
  - Use `Optional` for truly optional settings

- **openai_client.py**: Azure OpenAI client management
  - Uses factory pattern for creating clients
  - Implements lazy loading with `get_client()` method
  - Abstract base class for extensibility
  - Default implementation for standard use cases

#### 3. **Utilities Directory** (`utilities/`)
- Shared helper functions used across multiple agents
- Should be stateless and reusable
- Each utility module should focus on a specific domain

### Code Style Standards

#### Documentation
- **Module docstrings**: Every Python file must start with a docstring describing its purpose
- **Class docstrings**: Brief description on the class line, detailed description in the class body
- **Function docstrings**: Use Google-style docstrings with Args, Returns, and Raises sections
- Include type hints for all function parameters and return values

#### Type Hints
- Always use type hints for function signatures
- Import types from `typing` module (List, Dict, Optional, Any, etc.)
- Use `Optional[T]` for nullable parameters
- Use concrete types over `Any` when possible

#### Naming Conventions
- **Classes**: PascalCase (e.g., `JokesAgent`, `ArticleStore`)
- **Functions/Methods**: snake_case (e.g., `tell_joke`, `search_hacker_news`)
- **Variables**: snake_case (e.g., `client_factory`, `deployment_name`)
- **Constants**: UPPER_SNAKE_CASE (e.g., `MAX_RETRIES`, `DEFAULT_TIMEOUT`)
- **Private members**: Prefix with single underscore (e.g., `_client`, `_parse_response`)

#### Async/Await
- Use `async`/`await` for I/O-bound operations
- Prefix async functions with `async def`
- Use `asyncio.run()` when calling async functions from synchronous code
- Use `asyncio.gather()` for concurrent operations
- Limit concurrency with appropriate throttling (e.g., `max_concurrent` parameters)

#### Error Handling
- Use try-except blocks for operations that may fail
- Log errors with descriptive messages
- Return error information in dictionaries when appropriate (e.g., `{'error': 'description'}`)
- Don't fail silently - always provide feedback about errors

### Configuration Management

#### Environment Variables
- Store all secrets and configuration in `.env` file (never commit this file)
- Required variables:
  - `AZURE_OPENAI_API_KEY`: Azure OpenAI API key
  - `AZURE_OPENAI_ENDPOINT`: Azure OpenAI endpoint URL
  - `AZURE_OPENAI_DEPLOYMENT_NAME`: Deployment name for the model
- Optional variables:
  - `AZURE_OPENAI_API_VERSION`: API version (default: "2024-02-15-preview")
  - `AZURE_OPENAI_TIMEOUT`: Request timeout in seconds (default: 60)
  - `AZURE_OPENAI_MAX_RETRIES`: Max retry attempts (default: 3)

#### Settings Pattern
- Use Pydantic Settings for type-safe configuration
- Settings class should inherit from `BaseSettings`
- Configure `model_config` with `SettingsConfigDict`:
  - `env_file`: Point to `.env` file
  - `case_sensitive=False`: Allow case-insensitive env vars
  - `extra="ignore"`: Ignore extra env variables

### CLI Integration

#### Command-Line Interface
- Use `argparse` for CLI argument parsing
- Support multiple agents via `--agent` flag
- Support context via `--context` flag for agent-specific parameters
- Provide clear help messages with `--help`

**CLI Pattern**:
```python
parser = argparse.ArgumentParser(description="Application description")
parser.add_argument(
    "--agent",
    type=str,
    required=True,
    choices=["agent1", "agent2"],
    help="The agent to use"
)
parser.add_argument(
    "--context",
    type=str,
    default="",
    help="Context for the agent (optional free text)"
)
args = parser.parse_args()
```

### Database Standards

#### SQLite Usage
- Use SQLite for local data persistence
- Store database files in project root (e.g., `search_data.db`)
- Create wrapper classes for database operations (e.g., `ArticleStore`)
- Use parameterized queries to prevent SQL injection
- Include methods for CRUD operations and querying

### Web Scraping Standards

#### Using Playwright & BeautifulSoup
- Use `AsyncChromiumLoader` from langchain-community for dynamic pages
- Set `headless=True` for production scraping
- Parse HTML with BeautifulSoup4
- Extract data systematically with clear selectors
- Handle missing elements gracefully
- Validate content length before processing

**Scraping Pattern**:
```python
async def load_page(url: str) -> str:
    """Load a single page and return its HTML content."""
    loader = AsyncChromiumLoader([url], headless=True)
    html = await loader.aload()
    return html[0].page_content if html else ""

def extract_data(html_content: str) -> List[Dict[str, str]]:
    """Extract structured data from HTML content."""
    soup = BeautifulSoup(html_content, 'html.parser')
    # Extract data systematically
    return results
```

### AI Integration Standards

#### Azure OpenAI Usage
- Always use the `AzureOpenAIClientFactory` to create clients
- Get client lazily: `client = self.client_factory.get_client()`
- Get deployment name from settings: `deployment_name = self.client_factory.settings.azure_openai_deployment_name`
- Use structured prompts with system and user messages
- Always strip whitespace from responses: `.strip()`

**Chat Completion Pattern**:
```python
response = client.chat.completions.create(
    model=deployment_name,
    messages=[
        {"role": "system", "content": "System prompt defining behavior"},
        {"role": "user", "content": "User query or request"}
    ]
)
result = response.choices[0].message.content.strip()
```

#### LLM Filtering
- Use LLMs to intelligently filter data (e.g., relevance checks)
- Request structured output (JSON) when parsing LLM responses
- Provide clear criteria in prompts
- Handle malformed responses gracefully
- Use temperature=0 for deterministic outputs

### Testing & Quality

#### General Practices
- Test agents with small datasets first (e.g., `[:5]`)
- Add print statements for progress tracking
- Include summary statistics after operations
- Handle edge cases (empty results, errors, missing data)
- Skip/filter items that don't meet quality thresholds

### Comments & Logging

- Use comments to explain *why*, not *what* (code should be self-explanatory)
- Add separators for visual clarity in console output (e.g., `"="*80`)
- Print progress indicators for long-running operations
- Show counts and statistics after batch operations

### Import Organization
```python
"""Module docstring"""

# Standard library imports
import asyncio
import argparse
from typing import List, Dict, Optional

# Third-party imports
from openai import AzureOpenAI
from pydantic_settings import BaseSettings
from langchain_community.document_loaders import AsyncChromiumLoader
from bs4 import BeautifulSoup

# Local imports
from core.openai_client import AzureOpenAIClientFactory
from core.settings import Settings
```

## When Adding New Features

1. **New Agent**: Create a new subdirectory under `agents/` with its own `__init__.py`
2. **New Configuration**: Add to `Settings` class in `core/settings.py`
3. **New Utility**: Add to `utilities/` directory with appropriate module name
4. **CLI Integration**: Update `main.py` to add new agent choice and handler
5. **Dependencies**: Add to `pyproject.toml` dependencies array

## Best Practices Summary

✅ **DO:**
- Use type hints everywhere
- Write descriptive docstrings
- Handle errors gracefully
- Use async for I/O operations
- Keep agents modular and focused
- Store secrets in `.env` file
- Use factory pattern for clients
- Validate and filter data
- Provide user feedback

❌ **DON'T:**
- Commit `.env` file or secrets
- Use blocking calls for I/O
- Ignore errors silently
- Create monolithic agents
- Hardcode configuration values
- Use `Any` type unnecessarily
- Skip documentation
- Process unvalidated data

## Examples Reference

- **Simple Agent**: See `agents/jokes/jokes.py`
- **Complex Agent**: See `agents/analyzer/news_orchestrator.py`
- **Web Scraping**: See `agents/analyzer/search.py` and `agents/analyzer/blog_crawler.py`
- **Data Storage**: See `agents/analyzer/store.py`
- **Client Factory**: See `core/openai_client.py`
- **Settings**: See `core/settings.py`
- **CLI**: See `main.py`

