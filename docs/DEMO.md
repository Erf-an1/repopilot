# RepoPilot Demo Guide

## 1. Demo Objective

This demonstration presents the main capabilities of RepoPilot:

1. Analyzing a Python repository.
2. Understanding repository structure and dependencies.
3. Answering questions using repository context.
4. Generating AI-powered code change proposals.
5. Validating generated Python code and displaying a unified diff.

The demonstration uses a small example project and a local language model through LM Studio.

## 2. Prerequisites

Before starting the demonstration, make sure the following are available:

- Python 3.11 or newer.
- RepoPilot installed in its virtual environment.
- LM Studio installed.
- A compatible coding model downloaded and loaded in LM Studio.
- The LM Studio local server running on port `1235`.

The currently tested model is:

`qwen2.5-coder-3b-instruct`

## 3. Prepare the Environment

Open a terminal in the RepoPilot project directory:

```cmd
cd /d C:\Users\SHALLESS\Projects\repopilot
```

Activate the virtual environment:

```cmd
.venv\Scripts\activate
```

Make sure the project is installed:

```cmd
pip install -e .
```

## 4. Start the Local AI Model

Open LM Studio and load the Qwen coding model.

Alternatively, if the LM Studio CLI is available, run:

```cmd
lms load qwen2.5-coder-3b-instruct
lms server start
```

The local API server should be available at:

`http://localhost:1235/v1`

Keep the server running during the demonstration.

## 5. Demonstration Scenario

### Step 1: Repository Analysis

Run:

```cmd
python -m repopilot ./examples
```

Expected behavior:

- RepoPilot scans the example repository.
- Python files are analyzed.
- Functions, classes, and imports are identified.
- Internal dependencies are resolved.
- Circular dependencies are checked.
- An analysis report is displayed.

This demonstrates the static analysis capabilities of RepoPilot.

### Step 2: Start the AI Assistant

Run:

```cmd
python -m repopilot ./examples --provider lm_studio --chat
```

RepoPilot analyzes the repository and starts the interactive assistant.

### Step 3: Ask a Question

Enter:

```text
/ask Explain how calculate_area works
```

Expected behavior:

- RepoPilot identifies the relevant function.
- The corresponding source code is selected.
- A prompt is built using the selected context.
- The local AI model generates an explanation.

### Step 4: Generate a Code Change Proposal

Enter:

```text
/change Add a check that raises ValueError when radius is negative in calculate_area
```

Expected behavior:

1. The target selector identifies `calculate_area`.
2. The assistant retrieves its source code.
3. The code generator requests a modified version from the model.
4. The generated code is checked for Python syntax validity.
5. A unified diff is generated and displayed.

An example of the expected diff is:

```diff
--- original
+++ proposed
@@ -1,2 +1,4 @@
 def calculate_area(radius):
+    if radius < 0:
+        raise ValueError("Radius cannot be negative")
     return math.pi * radius ** 2
```

The exact output may vary depending on the model response.

**Important:** RepoPilot displays the proposed change but does not automatically modify the original source file.

### Step 5: Exit the Assistant

Enter:

```text
exit
```

## 6. Test Suite Demonstration

To demonstrate automated testing, return to the project terminal and run:

```cmd
pytest -v
```

To show code coverage:

```cmd
pytest --cov=repopilot --cov-branch --cov-report=term-missing
```

These tests verify individual components and important integration paths.

## 7. Safety and Validation

During the demonstration, highlight these points:

- Repository analysis uses static AST parsing.
- The AI receives selected source code as context.
- Generated code is syntax-validated before a proposal is returned.
- Changes are displayed as diffs.
- Original source files are not automatically overwritten.

This keeps the current code proposal workflow review-oriented.

## 8. Troubleshooting

### LM Studio connection error

Check that:

- The model is loaded.
- The local server is running.
- The configured API address is `http://localhost:1235/v1`.
- The selected model identifier matches the loaded model.

### Invalid generated Python code

The code validator rejects generated code that cannot be parsed as valid Python.

If this happens, retry the request or use a more precise instruction.

### Assistant starts but does not respond

Check that the LM Studio server is still running and that the model has finished loading.

## 9. Suggested Presentation Order

For a short project demonstration, use this order:

1. Introduce RepoPilot and its purpose.
2. Show the modular architecture.
3. Run repository analysis.
4. Explain how repository context is selected.
5. Ask the AI a question about an existing function.
6. Generate a code change proposal.
7. Show the syntax validation and unified diff.
8. Explain why the original file remains unchanged.
9. Briefly present the automated test results and current limitations.

## 10. Expected Outcome

At the end of the demonstration, the audience should understand that RepoPilot combines static Python code analysis with local AI assistance to help developers understand existing repositories and generate reviewable code change proposals.

The current version is a repository analysis and AI-assisted proposal tool, not yet a fully autonomous coding agent.