# RepoPilot

**An AI-assisted Python repository analysis and code modification tool.**

RepoPilot analyzes Python codebases, builds an understanding of their structure and dependencies, and uses AI to answer questions about the code or propose modifications to existing functions and classes.

It combines static code analysis with AI-powered assistance to help developers understand, navigate, and safely modify existing Python projects.

> **Current status:** RepoPilot supports Python repository analysis, context-aware AI assistance, validated code change proposals, and user-approved code modification. Changes are reviewed through unified diffs and are only applied when explicitly approved by the user.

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

### AI-Powered Code Modification

- Identifies potential code targets from natural language requests.
- Generates proposed modifications to functions or classes.
- Validates generated Python code using AST parsing.
- Checks that the generated code preserves the target's name and type.
- Validates that the target remains in its original structural scope.
- Produces unified diffs so users can review proposed changes.
- Supports explicit approval through `/apply`.
- Supports discarding proposals through `/reject`.
- Applies changes only to the selected target instead of overwriting the entire source file.
- Checks whether the source file has changed since the proposal was created.
- Validates the resulting Python file before writing it.
- Refreshes repository analysis after successfully applying a change.

### Safe Change Application

RepoPilot separates code generation from code application.

The workflow is:

1. The user requests a code modification.
2. RepoPilot generates and validates a proposed change.
3. A unified diff is displayed for review.
4. The user can apply the proposal using `/apply` or discard it using `/reject`.
5. Before writing, RepoPilot checks that the original file has not changed since the proposal was created.
6. The resulting file is validated before the modification is written.

This approach helps prevent accidental overwrites and gives the user control over AI-generated changes.

### AI Provider Support

RepoPilot uses a provider abstraction to separate AI functionality from the rest of the application.

Currently supported providers:

- **Mock Provider:** For development and testing.
- **LM Studio Provider:** For running local language models through an OpenAI-compatible API.

## Architecture

RepoPilot is organized into modular components:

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
| Code Validator | Validates generated Python code |
| Diff Generator | Produces unified diffs |
| Code Proposal | Coordinates code generation, validation, and diff creation |
| Change Applier | Safely applies approved code modifications |
| Provider Layer | Connects the application to AI providers |
| CLI | Provides the command-line interface |

## Documentation

Additional project documentation is available:

- [Architecture Guide](docs/ARCHITECTURE.md) — Explains the system architecture, components, and code modification workflow.
- [Demo Guide](docs/DEMO.md) — Provides setup instructions and a step-by-step demonstration of RepoPilot's main capabilities.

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

When `--chat` is enabled, RepoPilot analyzes the repository and starts the interactive assistant without printing the full analysis report.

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

The currently tested model is:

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
| `/apply` | Apply the pending code change |
| `/reject` | Discard the pending code change |
| `exit` | Exit the assistant |

You can also enter a question directly without using `/ask`.

### Example: Asking a Question

```text
You: /ask Which functions call the function add?
```

RepoPilot selects relevant repository context and asks the configured AI provider to identify the functions that call `add`.

### Example: Generating a Code Proposal

The following request demonstrates modifying an existing function while preserving the other functions and imports:

```text
You: /change Modify only the existing greet function in main.py. Replace the fixed numbers and fixed choice with user input. Ask the user to enter two numbers, display the four available operations, and ask the user to select one. Call the existing add, sub, mult, or devide function according to the selection. Preserve all existing imports and do not modify any other function or file.
```

RepoPilot identifies the target, generates a modification, validates the generated code, and displays a unified diff.

### Example: Applying a Proposed Change

After reviewing the diff:

```text
You: /apply
```

RepoPilot checks the original file, validates the resulting code, and applies the modification if the checks pass.

### Example: Rejecting a Proposed Change

If you do not want to apply the proposal:

```text
You: /reject
```

The pending proposal is discarded and the original source file remains unchanged.

**Important:** Generating a proposal does not modify source files. A modification is applied only after the user explicitly executes `/apply`.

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
- Natural language target selection uses lexical matching rather than embeddings or advanced semantic retrieval.
- Code change proposals are generated for selected functions or classes.
- Syntax validation does not guarantee behavioral correctness.
- RepoPilot does not automatically execute the repository's test suite after applying a change.
- The current implementation supports local AI inference through LM Studio and a mock provider.
- Repository analysis is currently focused on Python projects.
- AI-generated modifications may still require manual review and testing.

## Future Development

Potential future improvements include:

- More advanced semantic code retrieval.
- Additional cloud and local AI providers.
- Sandboxed test execution after code modifications.
- Iterative error correction based on test results.
- A web-based user interface.
- Support for additional programming languages.

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.
