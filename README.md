# RepoPilot

**An AI-assisted Python repository analysis and code change proposal tool.**

RepoPilot analyzes Python codebases, builds an understanding of their structure and dependencies, and uses an AI provider to answer questions about the code or generate proposed code changes.

It combines static code analysis with AI-powered assistance to help developers understand and modify existing Python projects.

> **Current status:** RepoPilot can analyze Python repositories, answer code-related questions, and generate validated code change proposals. Original source files are not modified automatically.

## Features

### Repository Analysis
- Recursively scans Python repositories.
- Identifies functions, classes, methods, imports, parameters, and function calls using Python AST.
- Resolves internal and external imports, including relative imports and aliases.
- Builds an internal dependency graph.
- Detects circular dependencies.
- Generates a repository analysis report.

### Context-Aware AI Assistant
- Answers questions about the repository.
- Selects relevant functions and classes based on user requests.
- Collects related functions across multiple files.
- Follows direct and transitive function dependencies.
- Supports class methods, inherited methods, and multiple inheritance when resolving related code.
- Builds prompts using selected repository context.

### AI-Powered Code Change Proposals
- Identifies potential code targets from natural language requests.
- Generates proposed modifications to functions or classes.
- Validates generated Python code using AST parsing.
- Produces unified diffs to show the proposed changes.
- Preserves original source files by presenting proposals without automatically applying them.

### AI Provider Support
RepoPilot uses a provider abstraction to separate AI functionality from the rest of the application.

Currently supported providers:
- **Mock Provider:** For development and testing.
- **LM Studio Provider:** For running local language models through an OpenAI-compatible API.

## Architecture

RepoPilot is organized into several components:

| Component | Responsibility |
|---|---|
| Scanner | Finds Python files in a repository |
| Analyzer | Extracts code structure using AST |
| Resolver | Resolves imports and dependencies |
| Graph | Builds dependency graphs and detects cycles |
| Context | Coordinates repository analysis |
| Context Selector | Selects relevant code and dependencies |
| Target Selector | Identifies potential code targets from requests |
| Assistant | Handles user questions and code change requests |
| Prompt Builder | Builds context-aware prompts |
| Code Generator | Generates proposed code modifications |
| Code Validator | Checks generated Python syntax |
| Diff Generator | Produces unified diffs |
| Provider Layer | Connects the application to AI providers |
| CLI | Provides the command-line interface |

## Requirements

- Python 3.11 or newer
- pip
- Git (recommended)
- LM Studio (optional, for local AI assistance)

## Installation

Clone the repository:

```bash
git clone https://github.com/Erf-an1/repopilot.git
cd repopilot
```

Create and activate a virtual environment:

**Windows:**

```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the project:

```bash
pip install -e .
```

Install testing dependencies:

```bash
pip install pytest pytest-cov
```

## Usage

### 1. Analyze a Python Repository

Run RepoPilot against a Python project:

```bash
python -m repopilot <project_path>
```

Example:

```bash
python -m repopilot ./examples
```

The command scans the repository, analyzes Python files, builds dependency information, and prints an analysis report.

### 2. Start the Interactive Assistant

RepoPilot supports an interactive command-line assistant.

Using the mock provider:

```bash
python -m repopilot ./examples --provider mock --chat
```

The mock provider is useful for testing the application flow without connecting to an actual language model.

### 3. Use a Local AI Model with LM Studio

To use a local language model:

1. Install and open [LM Studio](https://lmstudio.ai/).
2. Download and load a compatible coding model.
3. Start the local API server.
4. Make sure the server is available at `http://localhost:1235/v1`.

Then run:

```bash
python -m repopilot ./examples --provider lm_studio --chat
```

The current LM Studio provider uses the model identifier:

```text
qwen2.5-coder-3b-instruct
```

The model identifier and server configuration can be adjusted in the LM Studio provider implementation.

## Interactive Commands

Once the assistant starts, the following commands are available:

| Command | Description |
|---|---|
| `/ask <request>` | Ask a question about the repository |
| `/change <request>` | Generate a proposed code modification |
| `/help` | Display available commands |
| `exit` | Exit the assistant |

You can also enter a question directly without using `/ask`.

### Example: Asking a Question

```text
You: /ask Explain how calculate_area works
```

### Example: Generating a Code Proposal

```text
You: /change Add a check that raises ValueError when radius is negative in calculate_area
```

RepoPilot generates a proposed modification and displays its unified diff.

**Important:** The original source files are not modified automatically.

## Running Tests

Run the complete test suite:

```bash
pytest -v
```

Run tests with code coverage:

```bash
pytest --cov=repopilot --cov-report=term-missing
```

Run tests with branch coverage:

```bash
pytest --cov=repopilot --cov-branch --cov-report=term-missing
```

## Current Limitations

- Static analysis is based on Python AST and does not provide complete runtime or semantic understanding.
- Natural language target selection currently uses lexical matching rather than embeddings or advanced semantic retrieval.
- Code change proposals are generated for selected functions or classes; they are not automatically applied to source files.
- Generated code is checked for Python syntax validity, but the application does not currently execute the repository's test suite to verify behavioral correctness.
- The current implementation supports local AI inference through LM Studio and a mock provider.
- Repository analysis is currently focused on Python projects.

## Future Development

Potential future improvements include:

- More advanced semantic code retrieval.
- Additional cloud and local AI providers.
- Automated application of approved code changes.
- Sandboxed test execution and validation.
- Iterative error correction.
- A web-based user interface.
- Support for additional programming languages.

## License

No license has been specified yet.