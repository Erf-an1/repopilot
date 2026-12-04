# RepoPilot Architecture

## 1. Overview

RepoPilot is an AI-assisted Python repository analysis and code change proposal tool.

Its architecture combines static code analysis, dependency resolution, context selection, and AI-powered code generation.

The application currently provides three main capabilities:

- Understanding the structure and dependencies of Python repositories.
- Answering questions using relevant repository code as context.
- Generating validated code change proposals and unified diffs without modifying original source files.

The application follows a modular architecture in which repository analysis, AI interaction, code generation, and command-line interaction are separated into dedicated components.

## 2. High-Level Architecture

The main execution flow is:

```text
                    User
                     |
                     v
              Command-Line Interface
                  (__main__.py)
                     |
          +----------+----------+
          |                     |
          v                     v
   Repository Analysis     AI Assistant
          |                (assistant.py)
          v                     |
       Scanner                 |
          |                    |
          v                    |
       Analyzer                |
          |                    |
          v                    |
       Resolver                |
          |                    |
          v                    |
    Dependency Graph           |
          |                    |
          v                    |
       Context                 |
          |                    |
          +----------+---------+
                     |
                     v
              Context Selection
                     |
          +----------+----------+
          |                     |
          v                     v
     Target Selector      Context Selector
          |                     |
          +----------+----------+
                     |
                     v
                Prompt Builder
                     |
                     v
                Provider Layer
                     |
          +----------+----------+
          |                     |
          v                     v
      Mock Provider        LM Studio Provider
          |
          v
       AI Response
          |
          v
       Code Proposal
          |
          v
      Code Generator
          |
          v
      Code Validator
          |
          v
      Diff Generator
          |
          v
       User Reviews Diff
```

The diagram represents the main conceptual components. The exact execution path depends on whether the user requests repository analysis, asks a question, or requests a code change proposal.

## 3. Core Components

### 3.1. Command-Line Interface

**File:** `src/repopilot/__main__.py`

The CLI is the application's entry point.

Responsibilities:

- Parse command-line arguments.
- Start repository analysis.
- Display the analysis report.
- Initialize the selected AI provider when chat mode is enabled.
- Handle interactive commands such as `/ask`, `/change`, and `/help`.

### 3.2. Repository Scanner

**File:** `src/repopilot/scanner.py`

The scanner discovers Python files in the target repository.

Responsibilities:

- Traverse repository directories recursively.
- Identify Python source files.
- Ignore selected directories such as `.venv`, `.git`, and `__pycache__`.
- Collect file metadata.

### 3.3. Python Analyzer

**File:** `src/repopilot/analyzer.py`

The analyzer uses Python's Abstract Syntax Tree (AST) to extract structural information.

It identifies:

- Functions and asynchronous functions.
- Classes and methods.
- Function parameters.
- Import statements.
- Function calls.
- Class inheritance relationships.
- Source line information.

This is static analysis; the repository code is not executed during this stage.

### 3.4. Import Resolver

**File:** `src/repopilot/resolver.py`

The resolver examines import statements and determines whether imported modules or symbols refer to internal repository code or external dependencies.

It supports:

- Absolute imports.
- Relative imports.
- Import aliases.
- Module imports.
- Symbol imports.
- Import resolution status.

### 3.5. Dependency Graph

**File:** `src/repopilot/graph.py`

The graph component builds a representation of internal dependencies between repository modules.

It also detects circular dependencies using graph traversal.

### 3.6. Repository Context

**File:** `src/repopilot/context.py`

The repository context coordinates the analysis process and stores its results.

The `RepositoryContext` object contains:

- Project path.
- Discovered files.
- File analysis results.
- Dependency information.
- Circular dependencies.
- Analysis errors.

Other components use this shared context instead of independently scanning and analyzing the repository.

### 3.7. Context Selection

**File:** `src/repopilot/context_selector.py`

This component identifies code related to a selected function or class.

It supports:

- Function and method selection.
- Class selection.
- Related function discovery.
- Direct and transitive dependencies.
- Imported functions and module aliases.
- Same-file dependencies.
- Class method calls.
- Inherited methods, including cross-file inheritance and multiple inheritance.

The purpose is to provide relevant source code to the AI assistant rather than sending the entire repository.

### 3.8. Target Selection

**File:** `src/repopilot/target_selector.py`

The target selector identifies a potential function or class from a natural language request.

The current implementation uses lexical matching and candidate scoring. It returns no target when it cannot identify a unique best candidate.

It does not currently use embeddings or a semantic retrieval model.

### 3.9. AI Assistant

**File:** `src/repopilot/assistant.py`

`RepoPilotAssistant` coordinates interactions between the user, repository context, prompt builder, and AI provider.

Its main operations are:

- `ask()`: Answer questions using selected repository context.
- `propose_change()`: Generate a code change proposal for a specified target.
- `propose_change_from_request()`: Identify a target from a natural language request and generate a proposal.

### 3.10. Prompt Builder

**File:** `src/repopilot/prompt_builder.py`

The prompt builder combines the user's request with selected repository code and instructions for the AI model.

It encourages the model to rely on the supplied context and acknowledge when the available information is insufficient.

## 4. Code Proposal Pipeline

The code proposal process is divided into separate components.

### Code Generator

**File:** `src/repopilot/code_generator.py`

Sends the original target code, user request, and supporting import context to the selected AI provider.

It also cleans generated responses, including removing Markdown code fences when present.

### Code Validator

**File:** `src/repopilot/code_validator.py`

Validates generated Python code by parsing it with Python AST.

This checks syntax validity, not behavioral correctness.

### Diff Generator

**File:** `src/repopilot/diff_generator.py`

Compares the original target code with the generated code and produces a unified diff.

### Code Proposal Coordinator

**File:** `src/repopilot/code_proposal.py`

Coordinates generation, validation, and diff creation.

The result contains:

- Original code.
- Modified code.
- Generated diff.

The proposal is returned to the user for review. Original repository files are not automatically overwritten.

## 5. AI Provider Architecture

The provider layer separates AI model communication from application logic.

**Directory:** `src/repopilot/providers/`

Main components:

- `base.py`: Defines the abstract `AIProvider` interface.
- `factory.py`: Creates the requested provider.
- `mock.py`: Provides a mock implementation for testing.
- `lm_studio.py`: Communicates with a local model through an OpenAI-compatible HTTP API.

The assistant depends on the provider interface rather than a specific model implementation.

This makes it possible to add other providers without redesigning the assistant.

## 6. Data Flow

### Repository Analysis

1. The user provides a repository path.
2. The CLI calls `analyze_repository()`.
3. The scanner discovers Python files.
4. The analyzer extracts structural information.
5. The resolver identifies internal dependencies.
6. The graph component builds dependency relationships and detects cycles.
7. The context stores the results.
8. The report component generates a summary.

### Question Answering

1. The user submits a question.
2. The assistant selects relevant repository context.
3. Related functions and classes are collected when applicable.
4. The prompt builder prepares the prompt.
5. The selected provider generates a response.
6. The CLI displays the response.

### Code Change Proposal

1. The user submits a natural language change request.
2. The target selector identifies a potential target.
3. The assistant retrieves the target code and supporting import context.
4. The code generator requests a modified version from the AI provider.
5. The validator checks Python syntax.
6. The diff generator creates a unified diff.
7. The CLI displays the proposal for user review.

## 7. Design Principles

RepoPilot follows several design principles:

- **Modularity:** Each component has a focused responsibility.
- **Separation of Concerns:** Repository analysis, AI interaction, and code generation are separated.
- **Provider Independence:** The assistant uses an abstract provider interface.
- **Context Awareness:** Relevant code is selected before sending prompts to the model.
- **Safety:** Generated changes are presented as proposals rather than automatically applied.
- **Testability:** Components are designed to be tested independently.

## 8. Current Limitations

The current architecture has several limitations:

- Static analysis does not provide complete runtime or semantic understanding.
- Target selection relies on lexical matching.
- Code validation checks syntax but does not guarantee behavioral correctness.
- Repository tests are not automatically executed after generating a proposal.
- Generated proposals are not automatically applied to source files.
- The current implementation focuses on Python repositories.

These limitations define the scope of the current implementation and provide directions for future development.