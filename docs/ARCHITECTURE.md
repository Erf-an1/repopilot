# RepoPilot Architecture

## 1. Overview

RepoPilot is an AI-assisted Python repository analysis and code modification tool.

Its architecture combines static code analysis, dependency resolution, context selection, and AI-powered code generation.

The application currently provides four main capabilities:

- Understanding the structure and dependencies of Python repositories.
- Answering questions using relevant repository code as context.
- Generating validated code change proposals and unified diffs.
- Applying user-approved code changes through a controlled and validated process.

RepoPilot follows a modular architecture in which repository analysis, AI interaction, code generation, change validation, and command-line interaction are separated into dedicated components.

Code modifications are not applied automatically. Users review generated diffs and explicitly approve or reject pending proposals.

## 2. High-Level Architecture

The main conceptual execution flow is:

```text
                         User
                          |
                          v
                 Command-Line Interface
                      (__main__.py)
                          |
               +-----------+-----------+
               |                       |
               v                       v
        Repository Analysis       AI Assistant
               |                  (assistant.py)
               v                       |
            Scanner                   |
               |                      |
               v                      |
            Analyzer                  |
               |                      |
               v                      |
            Resolver                  |
               |                      |
               v                      |
        Dependency Graph              |
               |                      |
               v                      |
            Context <-----------------+
               |
               v
        Context Selection
               |
        +------+------+
        |             |
        v             v
  Target Selector  Context Selector
        |             |
        +------+------+
               |
               v
         Prompt Builder
               |
               v
         Provider Layer
               |
        +------+------+
        |             |
        v             v
   Mock Provider  LM Studio Provider
        |             |
        +------+------+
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
               |
        +------+------+
        |             |
        v             v
      /reject       /apply
        |             |
        v             v
  Discard Pending  Change Applier
                   (change_applier.py)
                       |
                       v
                 Safety Checks
                       |
                       v
                 File Modification
                       |
                       v
                Context Refresh
```

The diagram represents the main conceptual components. The exact execution path depends on whether the user requests repository analysis, asks a question, or requests a code change.

The code application pipeline is executed only after the user explicitly enters `/apply`.

## 3. Core Components

### 3.1. Command-Line Interface

**File:** `src/repopilot/__main__.py`

The CLI is the application's entry point.

Responsibilities:

- Parse command-line arguments.
- Start repository analysis.
- Display the analysis report when running outside chat mode.
- Initialize the selected AI provider when chat mode is enabled.
- Handle interactive commands such as `/ask`, `/change`, `/apply`, and `/reject`.
- Display generated responses, diffs, and application results.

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
- Function calls and qualified calls.
- Class inheritance relationships.
- Source line information.

This is static analysis; repository code is not executed during this stage.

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

The current implementation uses lexical matching, tokenization, and candidate scoring.

It considers matching words and candidate relevance instead of relying only on simple substring matching. It returns no target when it cannot identify a unique best candidate.

It does not currently use embeddings or a semantic retrieval model.

### 3.9. AI Assistant

**File:** `src/repopilot/assistant.py`

`RepoPilotAssistant` coordinates interactions between the user, repository context, prompt builder, AI provider, and code modification components.

Its main operations include:

- `ask()`: Answer questions using selected repository context.
- `propose_change()`: Generate a code change proposal for a specified target.
- `propose_change_from_request()`: Identify a target from a natural language request and generate a proposal.
- Applying a pending proposal through the change application component.
- Refreshing repository context after a successful code modification.

The assistant also manages pending proposals so that users can review, apply, or reject generated changes.

### 3.10. Prompt Builder

**File:** `src/repopilot/prompt_builder.py`

The prompt builder combines the user's request with selected repository code and instructions for the AI model.

It encourages the model to rely on the supplied context and acknowledge when the available information is insufficient.

## 4. Code Proposal and Application Pipeline

The code modification process is divided into separate components. Generating a proposal and applying that proposal are two distinct operations.

### Code Generator

**File:** `src/repopilot/code_generator.py`

Sends the original target code, user request, and supporting import context to the selected AI provider.

It also cleans generated responses, including removing Markdown code fences and handling duplicate imports when present in the supporting context.

### Code Validator

**File:** `src/repopilot/code_validator.py`

Validates generated Python code by parsing it with Python AST.

The validation checks syntax validity and the expected target structure.

This does not guarantee behavioral correctness.

### Diff Generator

**File:** `src/repopilot/diff_generator.py`

Compares the original target code with the generated code and produces a unified diff.

The diff allows users to inspect the proposed modification before deciding whether to apply it.

### Code Proposal Coordinator

**File:** `src/repopilot/code_proposal.py`

Coordinates code generation, validation, and diff creation.

The result contains:

- Original code.
- Modified code.
- Generated diff.

The proposal is returned to the user for review. At this stage, the original repository file remains unchanged.

### Change Applier

**File:** `src/repopilot/change_applier.py`

Responsible for safely applying a user-approved proposal to the original source file.

Before writing changes, it performs several checks:

- Resolves the target path and prevents modifications outside the repository.
- Checks whether the original file has changed since the proposal was created.
- Reads and writes supported UTF-8 source files.
- Replaces the selected target using its recorded source line range.
- Validates the resulting Python file with AST parsing.
- Checks the expected target identity and complete structural scope, including enclosing functions and classes.
- Preserves the original line-ending style.
- Preserves the original file permissions.
- Writes the result atomically using a temporary file and `os.replace()`.

If a safety check fails, the application is rejected instead of writing the proposed modification.

After a successful application, the assistant refreshes repository analysis so that subsequent questions and proposals use the updated source code.

### Proposal Approval and Rejection

The interactive CLI provides two commands:

- `/apply`: Approves and applies the pending proposal after the safety checks succeed.
- `/reject`: Discards the pending proposal without modifying the original source file.

This workflow keeps the user in control of code modifications.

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
8. The report component generates an analysis summary when running outside chat mode.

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
5. The validator checks the generated code.
6. The diff generator creates a unified diff.
7. The proposal is stored for user review.
8. The CLI displays the proposed changes.

The original source file remains unchanged during this process.

### Applying an Approved Change

1. The user reviews the generated diff.
2. The user enters `/apply`.
3. The assistant passes the pending proposal to the change applier.
4. The change applier verifies the target path and original file state.
5. The proposed modification is inserted into the selected target.
6. The resulting Python file is validated.
7. The validated result is written atomically.
8. The assistant refreshes repository analysis.
9. The CLI reports the application result.

If the user enters `/reject` instead, the pending proposal is discarded and the original source file remains unchanged.

## 7. Design Principles

RepoPilot follows several design principles:

- **Modularity:** Each component has a focused responsibility.
- **Separation of Concerns:** Repository analysis, AI interaction, code generation, and file modification are separated.
- **Provider Independence:** The assistant uses an abstract provider interface.
- **Context Awareness:** Relevant code is selected before sending prompts to the model.
- **User-Controlled Changes:** Generated modifications require explicit user approval.
- **Defensive Validation:** File state, target structure, paths, and Python syntax are checked before writing.
- **Atomic File Writing:** Changes are written through a temporary file to reduce the risk of partial writes.
- **Testability:** Components are designed to be tested independently.

## 8. Current Limitations

The current architecture has several limitations:

- Static analysis does not provide complete runtime or semantic understanding.
- Target selection relies on lexical matching rather than semantic retrieval.
- Code validation checks syntax and selected structural properties but does not guarantee behavioral correctness.
- Repository tests are not automatically executed after applying a change.
- The current implementation focuses on Python repositories.
- The application does not provide a fully autonomous multi-step coding workflow.
- Structural validation checks target identity and its enclosing scope, but does not guarantee complete semantic correctness.

These limitations define the scope of the current implementation and provide directions for future development.
